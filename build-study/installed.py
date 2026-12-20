"""Exercise an S10 executable only in an isolated, disposable ROS container."""
import json
import math
import os
from pathlib import Path
import pty
import signal
import subprocess
import sys
import tempfile
import time

DIRECTION = [1, 1, -1, 1, 1, -1, 1, -1, -1, 1, -1, 1, -1, -1, 1, -1]
OFFSET = [math.radians(x) for x in (-35, -145, 156, 0, 35, -145, 156, 0,
                                    -35, 145, -156, 0, 35, 145, -156, 0)]
HOME = [.05, -.35, .65, 0, -.05, -.35, .65, 0, .05, .35, -.65, 0, -.05, .35, -.65, 0]


def require_isolation():
    if not Path('/.dockerenv').is_file() or os.environ.get('ROS_LOCALHOST_ONLY') != '1':
        raise RuntimeError('Use the offline container described in build-study')
    if {x.name for x in Path('/sys/class/net').iterdir()} != {'lo'}:
        raise RuntimeError('Requires --network none')
    if any(list(Path('/dev').glob(glob)) for glob in ('ttyUSB*', 'ttyACM*', 'can*', 'input', 'serial')):
        raise RuntimeError('No robot or input devices allowed')


def values(message):
    joints = message.data.joints_data
    if len(joints) != 16:
        raise ValueError('Unexpected actuator count')
    rows = [[j.kp, j.position, j.kd, j.velocity, j.torque] for j in joints]
    if not all(math.isfinite(x) for row in rows for x in row):
        raise ValueError('Nonfinite command')
    if not all(j.control_word == 4 for j in joints):
        return None  # Ignore startup status requests.
    return rows


def check_frame(rows, edited):
    for i, (kp, _, kd, _, _) in enumerate(rows):
        k = i % 4
        want_p = (81. if edited else 80., 80., 80., 0.)[k]
        want_d = (2.25 if edited else 2., 2., 2., .8)[k]
        if abs(kp - want_p) > 2e-5 or abs(kd - want_d) > 1e-5:
            raise ValueError(f'Joint {i}, got {kp}/{kd}, expected {want_p}/{want_d}')


def check_results(folder):
    samples = {}
    for kind in ('full', 'edit'):
        for tree in ('base', 'trial'):
            rows = json.loads((folder / f'{tree}-{kind}.json').read_text())
            if len(rows) != 12:
                raise ValueError('Incomplete trace')
            for frame in rows:
                if len(frame) != 16 or any(len(x) != 5 for x in frame):
                    raise ValueError('Incomplete frame')
                check_frame(frame, kind == 'edit')
            samples[tree] = [x for frame in rows for row in frame for x in row]
        errors = [abs(a - b) for a, b in zip(samples['base'], samples['trial'])]
        if not all(math.isfinite(x) and x <= 2e-6 for x in errors):
            raise ValueError((kind, max(errors)))
        print(f'PASS installed {kind}: {len(errors)} fields compared, peak error {max(errors):.6g}')


def drive(node, binary, edited, log, terminal):
    import rclpy
    from drdds.msg import BatteryData, BatteryDataValue, ImuData, JointsData, JointsDataCmd

    inputs = [(node.create_publisher(cls, topic, 10), cls()) for cls, topic in
              ((JointsData, '/JOINTS_DATA'), (ImuData, '/IMU_DATA'), (BatteryData, '/BATTERY_DATA'))]
    js, imu, battery = [s for _, s in inputs]
    imu.data.acc_z = 9.81
    battery.data = [BatteryDataValue(battery_level=87)]
    for j in js.data.joints_data:
        j.velocity = j.torque = 0.
        j.motion_temp, j.driver_temp, j.status_word = 28., 26., 1
    observed = []
    node.create_subscription(JointsDataCmd, '/JOINTS_CMD', observed.append, 30)
    master, slave = terminal
    start = time.monotonic()
    proc = subprocess.Popen([str(binary)], stdin=slave, stdout=log, stderr=subprocess.STDOUT)
    steady, ramp, stand, idle, damping = [], 0, 0, 0, 0
    last_input = last_key = 0.
    sent = 0
    try:
        while time.monotonic() - start < 32:
            if proc.poll() is not None:
                raise RuntimeError(f'Early exit {proc.returncode}')
            now = time.monotonic()
            if now - last_input >= .004:
                last_input = now
                sent += 1
                # Every encoder changes during calibration. Hold a fixed pose
                # well before entering the policy for a comparable trace.
                shift = (1 + sent % 7) * .0001 if idle < 12 else 0.
                for i, j in enumerate(js.data.joints_data):
                    j.position = (HOME[i] + shift - OFFSET[i]) * DIRECTION[i]
                stamp = node.get_clock().now().to_msg()
                js.header.stamp = imu.header.stamp = stamp
                for publisher, msg in inputs:
                    publisher.publish(msg)
            rclpy.spin_once(node, timeout_sec=.001)
            for msg in observed:
                rows = values(msg)
                if rows is None:
                    continue
                kp, _, kd, _, _ = rows[0]
                if kp == 0 and kd == 0:
                    idle += 1
                elif kp == 120 and kd == 2:
                    stand += 1
                elif 15 <= kp < 81 and kd > 2.9:
                    ramp += 1
                elif kp == 0 and kd == 2 and len(steady) == 12:
                    damping += 1
                elif ramp and kp >= 80 and kd <= 2.25 and len(steady) < 12:
                    check_frame(rows, edited)
                    steady.append(rows)
            observed.clear()
            if damping >= 3:
                break
            if now - last_key >= .25:
                key = b''
                if len(steady) == 12:
                    key = b'r'
                elif stand >= 10 and not ramp:
                    key = b'c'
                elif idle >= 20 and not stand:
                    key = b'z'
                if key:
                    os.write(master, key)
                    last_key = now
        print('Frames idle, stand, policy ramp, steady, damping:',
              idle, stand, ramp, len(steady), damping)
        if min(idle, stand, ramp) < 10 or damping < 3 or len(steady) != 12:
            raise RuntimeError('Incomplete state machine sequence')
        proc.send_signal(signal.SIGINT)
        if proc.wait(timeout=8) != 0:
            raise RuntimeError('State machine shutdown failed')
        return steady
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def run(binary, kind, dest):
    require_isolation()
    import rclpy
    if kind not in ('full', 'edit') or not binary.is_file():
        raise ValueError('Expected the saved full or installed edit binary')
    rclpy.init(args=[])
    node = rclpy.create_node('s10_installed_test')
    terminal = pty.openpty()
    try:
        with tempfile.TemporaryFile() as log:
            try:
                rows = drive(node, binary.resolve(), kind == 'edit', log, terminal)
            finally:
                log.seek(0)
                text = log.read().decode(errors='replace')
                print('\n'.join(x for x in text.splitlines() if '---->' in x))
                if 'rl_control ------------> joint_damping' not in text:
                    print(text[-1800:])
        for transition in ('idle_state ------------> standup_state',
                           'standup_state ------------> rl_control',
                           'rl_control ------------> joint_damping'):
            if transition not in text:
                raise RuntimeError('Missing ' + transition)
        if any(x in text for x in ('Joint data error!', 'Driver status error!',
                                   'Motor temperture error!', 'IMU error!')):
            raise RuntimeError('Safety controller reported an error')
        dest.write_text(json.dumps(rows, allow_nan=False))
        print(f'PASS {dest.stem} state machine: steady hip {rows[0][0][0]}/{rows[0][0][2]}')
    finally:
        for fd in terminal:
            os.close(fd)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    if sys.argv[1] == 'compare':
        check_results(Path(sys.argv[2]))
    else:
        run(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
