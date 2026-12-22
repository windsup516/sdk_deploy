# Isolating the cost of the native rclcpp transport

This is an experimental branch for [S10 build challenge 2](https://developer.deeprobotics.cn/community/t/337).
OpenAI Codex prepared the build comparison and this note. This is not an updated award application.

The measured 6e4fd03 branch used a custom ROS 2 Jazzy receiver and publisher. Its inter-process
tests are not proof of full transport equivalence. Here the four interface headers and the base
state machine come **byte for byte** from aebe93a7db39ecfec01af40ba269b8456b733d94. The
previous compact-only files and build option are gone. This does not imply that all the other
application source changes amount solely to changes to build flags: the component factories,
header boundaries, control-parameter split and shared workspace build remain.

## Reproduce on a native ARM64 Linux host with Docker

Start at the root of a clean checkout of this branch with the upstream commit in its history.
The comparison uses fresh, disposable directories, makes no device available, and does not need
a robot or network access in the test container.

~~~bash
set -eu
image=ros:jazzy-ros-base
docker pull "$image"
test "$(uname -m)" = aarch64
for order in base-first trial-first; do
    dest=$(mktemp -d)
    mkdir "$dest/base" "$dest/trial"
    git archive aebe93a7db39ecfec01af40ba269b8456b733d94 | tar -xf - -C "$dest/base"
    git archive HEAD | tar -xf - -C "$dest/trial"
    docker run --rm --network none --cpus 4 -e S10_ORDER="$order" \
        -v "$dest:/work" -w /work "$image" bash trial/build-study/measure.sh
    docker run --rm --network none --cap-drop=ALL --cpus 4 \
        -v "$dest:/work:ro" -w /work "$image" bash trial/build-study/installed.sh
    printf 'Disposable comparison: %s\n' "$dest"
done
~~~

The harness times colcon from start through installation. In each tree it changes the same
two gain entries, keeps the build directory and times colcon again. It compares message and
service definitions, third-party code, policy files and the five restored headers before timing.
After timing it inspects the compiler dependency files of the measured application. It must
find the original hardware and DDS command headers, the rclcpp subscription and publisher,
and no compact executor. The installed executable, gain edits, replayed network-free telemetry,
message exports and generated files are checked separately.

A successful test job does not by itself meet the speed targets. For each order report both
trial / base ratios, including failures to reach 20% full and 10% incremental. The host is a
native ARM64 runner, not an S10 board. The old six timing pairs apply only to 6e4fd03.
