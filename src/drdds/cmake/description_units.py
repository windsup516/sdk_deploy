"""Compile the ROSIDL description sources once with disjoint static data."""
from pathlib import Path
import re
import sys

# Only file-scope variables from the Jazzy C description templates.
# Never rename the public API, type names, fields, or local statics.
PRIVATE = re.compile(
    r"^static[ \t]+(?:const[ \t]+)?\w+[ \t]+"
    r"(\w+__TYPE_NAME|\w+__EXPECTED_HASH|toplevel_type_raw_source|"
    r"(?:implicit|msg|srv|idl)_encoding)(?=\[|\s*=)", re.MULTILINE
)


def render(paths):
    lines = []
    for i, src in enumerate(paths):
        path = src.resolve(strict=True).as_posix()
        if '"' in path or '\n' in path or not path.endswith('__description.c'):
            raise ValueError(path)
        names = sorted(set(PRIVATE.findall(src.read_text(encoding='utf-8'))))
        lines.extend(f'#define {name} s10_d{i}_{name}' for name in names)
        lines.append(f'#include "{path}"')
        lines.extend(f'#undef {name}' for name in names)
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    output, *sources = map(Path, sys.argv[1:])
    if not sources or len(sources) != len(set(sources)):
        raise ValueError('expected distinct type description paths')
    output.write_text(render(sources), encoding='utf-8')
