# ARM workspace comparison

This branch tests the two-package S10 build with the same colcon arguments on both trees. Use a new native GNU Make workspace with the adjacent drdds and S10 packages, ROS 2 Jazzy and CMake 3.20 or later on Linux ARM64.

```sh
source /opt/ros/jazzy/setup.bash
CCACHE_DISABLE=1 colcon build --packages-up-to s10_sdk_deploy --cmake-args -DBUILD_PLATFORM=arm
```

This is a build test. Use an isolated copy of the sources. Both packages must be included on each build, even for parameter-only changes. The app consumes the staged executable from the drdds build. Building the app by itself can leave a stale executable. For conventional separate builds, select `-DS10_JAZZY_WORKSPACE=OFF` in a fresh tree. See [the measurement notes](README.md) for the compact ROS endpoint adapter and its inter-process scope.

Run `cmake -P build-study/test-native-defaults.cmake` to test the selection rules without a ROS installation. For the full comparison, use separate empty workspaces named base and trial, then run `bash trial/build-study/measure.sh` from their common parent. It edits the two copies of the gains. The base uses aebe93a. The runtime comparisons use isolated loopback and synthetic inputs.

Rapid gain edits can produce two different executables within the same
second. The shared stage forces installation of this program and restores
the original CMake install environment immediately afterwards. Run
`python3 build-study/test-stage-install.py` to check matching timestamps,
permissions and manifest entries in a temporary fixture. The full comparison
also checks the actual installed bytes before and after the gain edit.

## Jazzy type support

When the six expected Jazzy CMake extensions are present, the build
collects their generator commands and runs them in a single interpreter.
Each receives its original arguments, templates, input IDLs and output
list. The generated files remain inputs to their own libraries. A change
to any input can regenerate the group. Use `-DS10_SUPPORT_BATCH=OFF`
to keep the individual commands. The comparison requires the shared
interpreter on a clean ARM build and rejects a gain edit that reruns it.
