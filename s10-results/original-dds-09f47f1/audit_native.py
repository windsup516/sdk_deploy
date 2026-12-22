"""Recompute both S10 ARM timing pairs from a local excerpt or 'gh run view --log'.

The job and checkout are fixed study identifiers, not fetched or authenticated here.
For a full log we require the checkout SHA and ARM image before taking measurements.
"""
import json
import math
from pathlib import Path
import re
import sys

COMMIT = '09f47f192d64de7163923ee14c3e5f9ca74ef70a'
URL = 'https://github.com/windsup516/sdk_deploy/actions/runs/51029690387'
IMAGE = 'arm64 [ros@sha256:72ddfbf080e5aa3f12270626523dbfd8f38a2becb494ef19d40850196bf33adb]'
HEADERS = (
    'interface/robot/robot_interface.h',
    'interface/robot/hardware/dds_interface.hpp',
    'interface/robot/hardware/s10_interface.hpp',
    'interface/user_command/dds_command_interface.hpp',
    'state_machine/state_machine_base.h',
)
INPUTS = 'PASS component inputs: controller, gamepad, parameters, typed DDS, rclcpp publisher/subscription'
STAGES = ('full', 'edit')
LINES = ('=== base ', '=== trial ', 'Elapsed ', 'Identical source: ', 'Installed files: ',
         'full: ', 'edit: ', 'PASS component inputs: ', 'PASS installed ',
         'PASS trial-', 'PASS base-', 'PASS app-only ')


def extract(path):
    text = path.read_text(encoding='utf-8-sig').splitlines()
    clean = [re.sub(r'^\d{4}-\d\d-\d\dT[0-9:.]+Z ', '', s.split('\t')[-1]).strip()
             for s in text]
    if any('\t' in line for line in text):
        if COMMIT not in clean or IMAGE not in clean:
            raise ValueError('expected source checkout and ARM image not found')
    return [line for line in clean if line.startswith(LINES)]


def summarize(lines):
    """Validate per-run records in order; never match a check in the other run."""
    remaining = iter(lines)

    def expect(wanted):
        got = next(remaining, None)
        if got != wanted:
            raise ValueError(f'expected {wanted!r}, got {got!r}')

    pairs = []
    for order in (('base', 'trial'), ('trial', 'base')):
        for path in HEADERS:
            expect('Identical source: ' + path)
        record = {}
        for build in order:
            for phase in STAGES:
                expect(f'=== {build} {phase} ===')
                row = next(remaining, '')
                match = re.fullmatch(r'Elapsed ' + phase + r' ([0-9]+(?:\.[0-9]+)?)', row)
                if not match:
                    raise ValueError(f'bad {phase} timing: {row!r}')
                elapsed = float(match[1])
                if not math.isfinite(elapsed) or not 0 < elapsed < 600:
                    raise ValueError('unexpected build duration')
                record[f'{build}_{phase}'] = elapsed
                expect('Installed files: 578')
        for phase, limit in zip(STAGES, (0.20, 0.10)):
            base, trial = record['base_' + phase], record['trial_' + phase]
            ratio = trial / base
            expect(f'{phase}: {base:.3f} -> {trial:.3f} s, ratio {ratio:.3%}')
            record[phase + '_ratio'] = ratio
            record[phase + '_goal'] = ratio <= limit
            record[phase + '_margin_s'] = limit * base - trial
        expect(INPUTS)
        for build in ('base', 'trial'):
            for phase, gains in zip(STAGES, ('80.0/2.0', '81.0/2.25')):
                expect(f'PASS {build}-{phase} state machine: steady hip {gains}')
        for phase in STAGES:
            expect(f'PASS installed {phase}: 960 fields compared, peak error 0')
        pairs.append(record)
    for phase in STAGES:
        expect(f'PASS app-only {phase}: gain object, linked and installed executable match')
    if next(remaining, None) is not None:
        raise ValueError('unexpected extra records')
    return dict(commit=COMMIT, url=URL, order=['base-first', 'trial-first'],
                timings=pairs, restored=sorted(HEADERS), installed_comparisons=4,
                fields_per_comparison=960, peak_error=0, physical_robot=False)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: python3 audit_native.py selected.txt')
    print(json.dumps(summarize(extract(Path(sys.argv[1]))), indent=1))
