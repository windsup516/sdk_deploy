"""Cross-check the archived pairs with the same checks as the first attempt."""
import hashlib
import io
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
from statistics import median
import sys

from verify import require, select, verify

HERE = Path(__file__).resolve().parent
NAMES = ["measurements.txt", "measurements-2.txt", "measurements-3.txt"]
DIGEST = "72ddfbf080e5aa3f12270626523dbfd8f38a2becb494ef19d40850196bf33adb"


def extract(text):
    return "".join(row + "\n" for row in select(text))


def read_attempt(text):
    with redirect_stdout(io.StringIO()):
        verify(text)
    rows = list(select(text))
    require(rows.count("arm64 [ros@sha256:" + DIGEST + "]") == 1, "image")
    for expected in ("ROS jazzy", "cmake version 3.28.3", "c++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0"):
        require(rows.count(expected) == 2, "toolchain " + expected)
    starts = [i for i, row in enumerate(rows) if row.startswith("Workspace order: ")]
    results = []
    for i, first in enumerate(starts):
        group = rows[first:starts[i+1] if i+1 < len(starts) else None]
        differing = [line.split()[7] for line in group if line.startswith("Byte offsets with")]
        require(sorted(differing) == ["RobotStatus.cdr", "nonempty-status.cdr"], "CDR field reports")
        row = {}
        for key in ("full", "edit"):
            # Use raw seconds, not the rounded log summary.
            raw = [Decimal(line.split()[-1]) for line in group if line.startswith("Elapsed " + key + " ")]
            require(len(raw) == 2, "elapsed pair")
            base, trial = raw if i == 0 else raw[::-1]
            shown = f"{key}: {base:.3f} -> {trial:.3f} s, ratio {100 * trial / base:.3f}%"
            require(group.count(shown) == 1, "rounded ratio")
            row[key] = base, trial, 100 * trial / base
        results.append(row)
    return results


def summarize(contents):
    require(len(contents) == len(NAMES), "expected three attempts")
    require(len(set(contents)) == len(NAMES), "duplicate record")
    entries = [read_attempt(s) for s in contents]
    table = []
    for attempt, pair in enumerate(entries, 1):
        for order, values in zip(["原厂先", "优化版先"], pair):
            full, edit = values["full"], values["edit"]
            table.append(f"| {attempt} | {order} | {full[0]:.3f} | {full[1]:.3f} | {full[2]:.3f}% | "
                         f"{edit[0]:.3f} | {edit[1]:.3f} | {edit[2]:.3f}% |")
    table.append("")
    for key, label in [("full", "全量"), ("edit", "改参")]:
        ratios = [v[key][2] for pair in entries for v in pair]
        table.append(f"{label}占比中位数 {median(ratios):.3f}%，范围 {min(ratios):.3f}%–{max(ratios):.3f}%。")
    return "\n".join(table)


def checked_sources(root, args):
    manifest = (root / "measurements.sha256").read_text(encoding="utf-8")
    require(not args or len(args) == len(NAMES), "provide all three raw logs in order")
    contents = []
    for i, name in enumerate(NAMES):
        data = (root / name).read_bytes().replace(b"\r\n", b"\n")
        require(f"{hashlib.sha256(data).hexdigest()}  {name}" in manifest.splitlines(), name)
        sample = data.decode("utf-8")
        if args:
            raw = Path(args[i]).read_text(encoding="utf-8")
            require(extract(raw) == sample, f"attempt {i+1} excerpt mismatch")
        contents.append(sample)
    return contents


if __name__ == "__main__":
    print(summarize(checked_sources(HERE, sys.argv[1:])))
