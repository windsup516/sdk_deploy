"""Cross-check installed development files and global C entry points."""
from difflib import unified_diff
from pathlib import Path
import subprocess


def exported(path):
    out = subprocess.check_output(
        ['nm', '-D', '--defined-only', '--format=posix', str(path)], text=True)
    return {row.split()[0] for row in out.splitlines()
            if len(row.split()) > 1 and row.split()[1] == 'T'
            and not row.startswith('_Z')}


def inventory(root):
    root = Path(root, 'install/drdds')
    paths = [p for p in root.rglob('*') if p.is_file()]
    api = {p.relative_to(root): exported(p) for p in paths if p.suffix == '.so'}
    files = {p.relative_to(root): p.read_bytes() for p in paths
             if p.suffix in {'.h', '.hpp', '.idl', '.msg', '.srv', '.py', '.rs', '.json'}}
    return api, files


a, u = inventory('base')
b, v = inventory('trial')
assert a and a.keys() == b.keys()
assert u and u.keys() == v.keys()
for path, exports in a.items():
    if exports != b[path]:
        raise RuntimeError((str(path), sorted(exports ^ b[path])[:8]))
deltas = [str(p) for p in u if u[p] != v[p]]
print('Global C functions:', sum(map(len, a.values())), 'in', len(a), 'libraries')
print('Development files:', len(u), 'content deltas:', len(deltas), deltas[:6])
if deltas:
    raise RuntimeError('Review differences in installed interface content')


def generated(tree):
    build = Path(tree, 'build/drdds')
    extensions = {'.cpp', '.c', '.h', '.hpp', '.py', '.rs', '.json'}
    return {p.relative_to(build): p.read_bytes()
            for folder in build.glob('rosidl_*/drdds')
            for p in folder.rglob('*') if p.is_file() and p.suffix in extensions}


original, candidate = generated('base'), generated('trial')
if not original or original.keys() != candidate.keys():
    raise RuntimeError(('Generated file set', sorted(original.keys() ^ candidate.keys())[:8]))
changed = [str(path) for path in original if original[path] != candidate[path]]
print('Generated sources and descriptions:', len(original), 'content deltas:', len(changed))
if changed:
    for path in sorted(set(original) & set(candidate)):
        if original[path] != candidate[path]:
            print('First generated source difference', path)
            print(''.join(unified_diff(original[path].decode().splitlines(True),
                                       candidate[path].decode().splitlines(True),
                                       'base', 'trial', n=2))[:2000])
            break
    raise RuntimeError(('Generated file contents', changed[:8]))
