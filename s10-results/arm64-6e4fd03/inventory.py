"""Compare the two S10 package trees at the pinned commits, without checkout."""
from pathlib import Path
import argparse
import json
import subprocess

UPSTREAM = "aebe93a7db39ecfec01af40ba269b8456b733d94"
CANDIDATE = "6e4fd03959b7d525111e8de5311919daa6e00d8e"
SDK = "src/S10_sdk_deploy/"
DDS = "src/drdds/"
SECTIONS = {
    "eigen": SDK + "third_party/eigen/",
    "gamepad": SDK + "third_party/gamepad/",
    "onnxruntime": SDK + "third_party/onnxruntime/",
    "policy": SDK + "policy/",
    "robot_description": SDK + "S10_description/",
    "msg": DDS + "msg/",
    "srv": DDS + "srv/",
}


def trees(repo, commit):
    raw = subprocess.check_output([
        "git", "-C", str(repo), "--no-replace-objects", "ls-tree", "-r", "-z",
        commit, "--", SDK, DDS,
    ])
    result = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        record, filename = item.split(b"\t", 1)
        mode, kind, obj = record.decode("ascii").split()
        name = filename.decode("utf-8")
        if kind != "blob" or name in result:
            raise ValueError(f"Unexpected or duplicate entry {name}")
        result[name] = (mode, obj)
    if not all(any(s.startswith(p) for s in result) for p in (SDK, DDS)):
        raise ValueError("Expected both package trees")
    return result


def compare(before, after):
    missing = sorted(before.keys() - after.keys())
    changed = sorted(k for k in before.keys() & after.keys() if before[k] != after[k])
    added = sorted(after.keys() - before.keys())
    kept = {name: 0 for name in SECTIONS}
    protected = []
    for section, prefix in SECTIONS.items():
        files = {name for name in before if name.startswith(prefix)}
        kept[section] = len(files)
        if not files:
            raise ValueError(f"Missing input section {prefix}")
        protected.extend(k for k in added + changed if k.startswith(prefix))
    if missing or protected:
        raise ValueError(f"Missing paths {missing[:5]}, protected changes {protected[:5]}")
    return {
        "upstream": UPSTREAM, "candidate": CANDIDATE,
        "scope": [SDK, DDS], "original_files": len(before), "candidate_files": len(after),
        "unchanged": len(before) - len(changed), "preserved_sections": kept,
        "changed": changed, "added": added, "missing": missing,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path, nargs="?", default=Path.cwd())
    args = p.parse_args()
    result = compare(trees(args.repo, UPSTREAM), trees(args.repo, CANDIDATE))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
