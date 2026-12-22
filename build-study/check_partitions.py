"""Check factory ownership in actual native build objects, not just the Make rules."""
from pathlib import Path
import re
import subprocess
import sys

GROUPS = {
    'telemetry.cpp.o': ('JointsData', 'ImuData'),
    'auxiliary.cpp.o': ('BatteryData', 'Steer'),
    'commands.cpp.o': ('String',),
}
FACTORIES = {x for names in GROUPS.values() for x in names}
NAME = re.compile(r'rclcpp::Node::create_subscription<(?:drdds|std_msgs)::msg::(\w+?)_?<')
UNKNOWN = re.compile(r'^\s*U\s')
DEFINED = re.compile(r'^[0-9a-fA-F]+\s+[TW]\s')


def endpoints(text, kind):
    result = []
    for row in text.splitlines():
        if not kind.search(row):
            continue
        hit = NAME.search(row)
        if hit:
            result.append(hit[1])
    return sorted(result)


def audit(table):
    if set(table) != set(GROUPS) | {'unity_0_cxx.cxx.o'}:
        raise ValueError('unexpected transport object layout: ' + str(sorted(table)))
    for obj, items in GROUPS.items():
        names = endpoints(table[obj], DEFINED)
        if names != sorted(items):
            raise ValueError(f'{obj}: expected {items}, found {names}')
    users = table['unity_0_cxx.cxx.o']
    if endpoints(users, DEFINED):
        raise ValueError('factory emitted again in the transport unity unit')
    if endpoints(users, UNKNOWN) != sorted(FACTORIES):
        raise ValueError('unresolved call list differs: ' + str(endpoints(users, UNKNOWN)))


def check_partitions(directory):
    objects = list(directory.rglob('*.o'))
    if len({o.name for o in objects}) != len(objects):
        raise ValueError('duplicate object name')
    table = {}
    for obj in sorted(objects):
        table[obj.name] = subprocess.check_output(
            ['nm', '-C', '-g', str(obj)], text=True)
        print(f'{obj.name}: {obj.stat().st_size} bytes, '
              f'provides {endpoints(table[obj.name], DEFINED)}, '
              f'requires {endpoints(table[obj.name], UNKNOWN)}')
    audit(table)
    print('PASS explicit factory ownership: all five typed subscriptions, no replacement')


if __name__ == '__main__':
    check_partitions(Path(sys.argv[1]))
