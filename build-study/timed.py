"""Time the complete colcon command, including configuration and installation."""
from pathlib import Path
import subprocess
import sys
import time

kind, *cmd = sys.argv[1:]
print("Running", cmd, flush=True)
begin = time.perf_counter()
result = subprocess.run(cmd, stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
delta = time.perf_counter()-begin
Path(kind+".log").write_bytes(result.stdout)
for line in result.stdout.decode(errors="replace").splitlines():
    if line.startswith(("Starting >>>", "Finished <<<", "Summary:", "Failed <<<", "Aborted <<<")):
        print(line)
print("Elapsed", kind, delta, flush=True)
if result.returncode:
    print(result.stdout.decode(errors="replace")[-6500:])
    for file in Path("log/latest_build").glob("*/stderr.log"):
        print(file.read_text(errors="replace")[:3500])
    sys.exit(result.returncode)
Path(kind+".seconds").write_text(str(delta)+"\n")
