"""Run the local wrappers of all six installed Jazzy support generators."""
from pathlib import Path
import runpy
import sys


def commands(argv):
    items = []
    for arg in argv:
        if arg == '--s10-next':
            items.append([])
        elif items:
            items[-1].append(arg)
        else:
            raise ValueError("missing generator boundary")
    names = {'s10_rosidl_typesupport_' + kind + lang + '.py'
             for kind in ('', 'introspection_', 'fastrtps_') for lang in ('c', 'cpp')}
    if len(items) != len(names) or any(not group for group in items):
        raise ValueError("missing type support generator")
    if {Path(args[0]).name for args in items} != names:
        raise ValueError("duplicate or unexpected type support generator")
    return items


def generate(items):
    saved = sys.argv
    try:
        for args in items:
            sys.argv = args
            runpy.run_path(args[0], run_name='__main__')
    finally:
        sys.argv = saved
    print("Completed all six Jazzy type support generators", flush=True)


if __name__ == '__main__':
    generate(commands(sys.argv[1:]))
