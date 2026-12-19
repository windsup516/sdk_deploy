"""Edit the same two defaults in a disposable build tree, once."""
from pathlib import Path

directory = Path("src/S10_sdk_deploy/run_policy")
src = directory / "s10_gains.inc"
if not src.exists():
    src = directory / "s10_policy_runner.hpp"
body = src.read_text()
for before, after in [("80, 80, 80, 0.", "81, 80, 80, 0."),
                      ("2, 2, 2, 0.8", "2.25, 2, 2, 0.8")]:
    if body.count(before) != 1:
        raise SystemExit(f"expected exactly one {before!r} in {src}")
    body = body.replace(before, after)
    print(src, before, "->", after)
src.write_text(body)
