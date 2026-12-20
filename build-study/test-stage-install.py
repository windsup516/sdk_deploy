"""Test rapid reinstalls of the staged app without ROS or robot hardware."""
import os
from pathlib import Path
import subprocess
import tempfile


def run(*args):
    subprocess.run(["cmake", *args], check=True)


def main():
    src = Path(__file__).resolve().parents[1] / "src/S10_sdk_deploy"
    os.environ["ROS_DISTRO"] = "jazzy"
    with tempfile.TemporaryDirectory(prefix="s10-stage-") as scratch:
        root = Path(scratch)
        stage = root / "drdds/s10-stage"
        stage.mkdir(parents=True)
        binary = stage / "rl_deploy"
        build = root / "s10_sdk_deploy"
        prefix = root / "install"
        installed = prefix / "lib/s10_sdk_deploy/rl_deploy"
        (stage / "native-arm.txt").write_text(str(src))
        (stage / "app.cmake").write_text(
            f"set(s10_tree [==[{src}]==])\nset(s10_platform arm)\n"
            f"set(s10_profile Release)\nset(s10_program [==[{binary}]==])\n")
        (root / "ament_cmakeConfig.cmake").write_text(
            "macro(ament_package)\nendmacro()\n")
        now = 1_740_000_000_000_000_000
        for i, data in enumerate((b"gain=80", b"gain=81", b"gain=82", b"gain=82")):
            binary.write_bytes(data)
            stamp = now + (0 if i == 0 else 5_000_000)
            os.utime(binary, ns=(stamp, stamp))
            if i == 0:
                run("-S", src, "-B", build, f"-Dament_cmake_DIR={root}",
                    "-DBUILD_PLATFORM=arm")
            run("--install", build, "--prefix", prefix)
            if installed.read_bytes() != data:
                raise ValueError(f"stale installation at edit {i}")
            if not os.access(installed, os.X_OK):
                raise ValueError("missing executable permission")
            if str(installed) not in (build / "install_manifest.txt").read_text().splitlines():
                raise ValueError("program missing from the install manifest")
        print("PASS executable permissions, manifest, same-second and identical-mtime edits")


if __name__ == "__main__":
    main()
