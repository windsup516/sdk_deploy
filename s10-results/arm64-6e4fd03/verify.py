"""Recompute the two paired measurements for 6e4fd03, using only the standard library."""
import math
from pathlib import Path
import re
import sys


def require(ok, what):
    if not ok:
        raise ValueError(what)


def select(text):
    # Accept gh run view --log or its plain-text measurement excerpt.
    keep = re.compile(
        r"^(?:Workspace order:|=== (?:base|trial) |Running \['colcon'|Elapsed |"
        r"(?:edit|full): |Installed files:|Matched installed executable|"
        r"(?:read|write) /work/.*cdr:|Byte offsets with the same decoded fields:|"
        r"[0-9a-f]{64}  (?:edit|full)\.trace$|PASS[: ]|(?:standalone|base|split) PASS gamepad |"
        r"Global C functions:|Development files:|Generated sources and descriptions:|"
        r"src/S10_sdk_deploy/run_policy/|\[ *[0-9]+%\] (?:Building C(?:XX)? object |"
        r"Linking CXX executable rl_deploy$)|arm64 \[ros@|cmake version |c\+\+ \(Ubuntu|"
        r"Common generator PYTHONHASHSEED=|ROS jazzy$)")
    for line in text.splitlines():
        value = re.sub(r"^.*?\d\d:\d\d:\d\d\.\d+Z ", "", line)
        if keep.match(value):
            yield value


def verify(text):
    rows = list(select(text))
    parts = [i for i, row in enumerate(rows) if row.startswith("Workspace order:")]
    require(len(parts) == 2, "expected two orders")
    cmd = "Running ['colcon', 'build', '--packages-up-to', 's10_sdk_deploy', '--cmake-args', '-DBUILD_PLATFORM=arm']"
    for label in ["base", "standalone", "split"]:
        require(rows.count(label + " PASS gamepad 20 mode decisions and 2 axis updates") == 1, label)
    for kind in ["full", "edit"]:
        require(rows.count(f"PASS app-only {kind}: gain object, linked and installed executable match") == 1, kind)
    require(rows.count("PASS: 1274 inference ticks, 560 output fields, 112 control words. Peak absolute error 1.95e-07.") == 2, "loopbacks")
    require(rows.count("PASS executable permissions, manifest, same-second and identical-mtime edits") == 1, "installer")
    for index, first in enumerate(parts):
        group = rows[first:parts[1] if not index else len(rows)]
        order = ["base", "trial"] if not index else ["trial", "base"]
        require(group[0] == "Workspace order: " + " ".join(order), "order")
        for entry, count in [
            (cmd, 4), ("Installed files: 578", 4),
            ("Global C functions: 907 in 11 libraries", 1),
            ("Generated sources and descriptions: 545 content deltas: 0", 1),
            ("Development files: 371 content deltas: 0 []", 1),
            ("Matched installed executable to the shared build", 2),
            ("PASS component inputs: controller, gamepad, parameters, DDS, executor", 1),
            ("PASS: decoded ROS fields and corresponding ONNX outputs (full and edit) agree.", 1),
        ]:
            require(group.count(entry) == count, entry)
        for tree in order:
            require(f"read /work/{tree}.cdr: 29 CDR samples, all decoded fields equal" in group, tree)
        keys = [(tree, kind) for tree in order for kind in ["full", "edit"]]
        starts = [i for i, line in enumerate(group) if line.startswith("=== ")]
        require(len(starts) == 4, "workspaces")
        end = next(i for i, row in enumerate(group) if row.startswith("full: "))
        seconds = {}
        for i, (tree, kind) in enumerate(keys):
            section = group[starts[i]:starts[i + 1] if i < 3 else end]
            require(section[0] == f"=== {tree} {kind} ===" and section.count(cmd) == 1, "build identity")
            values = [float(x.split()[-1]) for x in section if x.startswith("Elapsed " + kind + " ")]
            require(len(values) == 1 and math.isfinite(values[0]) and values[0] > 0, "elapsed seconds")
            seconds[tree, kind] = values[0]
            if kind == "edit":
                src = "s10_policy_runner.hpp" if tree == "base" else "s10_gains.inc"
                for change in ("80, 80, 80, 0. -> 81, 80, 80, 0.", "2, 2, 2, 0.8 -> 2.25, 2, 2, 0.8"):
                    require(f"src/S10_sdk_deploy/run_policy/{src} {change}" in section, "gain edit")
                compiled = [x.split("/")[-1] for x in section if "] Building C" in x]
                expected = "main.cpp.o" if tree == "base" else "s10_gains.cpp.o"
                require(compiled == [expected], f"incremental build lines: {compiled}")
            gain = "80.0/2.0" if kind == "full" else "81.0/2.25"
            require(f"PASS {tree}-{kind} state machine: steady hip {gain}" in group, "installed gains")
        traces = {}
        print(group[0])
        for kind, limit in [("full", 0.2), ("edit", 0.1)]:
            a, b = seconds["base", kind], seconds["trial", kind]
            result = f"{kind}: {a:.3f} -> {b:.3f} s, ratio {b/a:.3%}"
            require(group.count(result) == 1 and b <= limit*a, result)
            require(f"PASS installed {kind}: 960 fields compared, peak error 0" in group, "outputs")
            digest = [x.split()[0] for x in group if x.endswith("  " + kind + ".trace")]
            require(len(digest) == 2 and digest[0] == digest[1], "paired inference")
            traces[kind] = digest[0]
            print(result, f"margin {limit*a-b:.5f} s")
        require(traces["full"] != traces["edit"], "inference did not change")
        print("Different CDR bytes:", [x.split()[7] for x in group if x.startswith("Byte offsets with")])
    print("PASS paired timings and selected checks for the recorded run")


if __name__ == "__main__":
    log = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("measurements.txt")
    verify(log.read_text(encoding="utf-8"))
