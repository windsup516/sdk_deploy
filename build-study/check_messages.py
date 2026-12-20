"""Test both directions across independent ROS installations, without networking."""
from pathlib import Path
import sys
from rclpy.serialization import serialize_message, deserialize_message
import drdds.msg as msg
import drdds.srv as srv


def samples():
    root = Path("src/drdds")
    for path in sorted((root / "msg").glob("*.msg")):
        yield path.stem, getattr(msg, path.stem)()
    for path in sorted((root / "srv").glob("*.srv")):
        service = getattr(srv, path.stem)
        yield path.stem + "Request", service.Request()
        yield path.stem + "Response", service.Response()
    battery = msg.BatteryDataValue(voltage=2493, current=-132, battery_level=49,
                                   battery_temperature=[21.5, 22.25, 22.75])
    yield "battery-value", battery
    yield "battery-array", msg.BatteryData(data=[battery, battery])
    status = msg.RobotStatus(robot="S10", current_state="stand", requested_state="move",
                             rejected_commands=115, command_updates=23, telemetry_fresh=True)
    status.command.linear.x = .05
    status.joints.name = ["a", "b", "c"]
    status.joints.position = [.25, .5, -.75]
    yield "nonempty-status", status
    yield "steer", msg.Steer(data=msg.SteerValue(x=.125, y=-.125, yaw=.5))
    joints = msg.JointsData()
    joints.data.joints_data[15].velocity = -6.25
    yield "joints", joints
    yield "command", srv.StdSrvInt32.Request(command=-1337)
    yield "result", srv.StdSrvInt32.Response(result=428)


def main(action, folder):
    directory = Path(folder)
    if action not in ("write", "read"):
        raise SystemExit("expected write or read")
    if action == "write":
        directory.mkdir()
    count = 0
    for name, expected in samples():
        file = directory / (name + ".cdr")
        if action == "write":
            file.write_bytes(serialize_message(expected))
        decoded = deserialize_message(file.read_bytes(), type(expected))
        if expected != decoded:
            raise RuntimeError(f"{file}: decoded fields differ")
        count += 1
    if count != len(list(directory.glob("*.cdr"))) or count != 29:
        raise RuntimeError(f"incorrect fixture count: {count}")
    print(f"{action} {directory}: {count} CDR samples, all decoded fields equal")


if __name__ == "__main__":
    main(*sys.argv[1:])
