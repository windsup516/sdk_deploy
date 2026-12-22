> **Original DDS comparison only.** This experimental branch is not the timed 6e4fd03 submission.
> No new hardware or speed claim is made here. Both protected comparisons use fresh trees and the
> original application endpoints. See [the test protocol](ORIGINAL-DDS.md). Older compact-adapter
> instructions below describe the historical branch, not a supported option in this checkout.

# ARM workspace comparison

This branch tests the two-package S10 build with the same colcon arguments on both trees. Use a new native GNU Make workspace with the adjacent drdds and S10 packages, ROS 2 Jazzy and CMake 3.20 or later on Linux ARM64.

```sh
source /opt/ros/jazzy/setup.bash
CCACHE_DISABLE=1 colcon build --packages-up-to s10_sdk_deploy --cmake-args -DBUILD_PLATFORM=arm
```

This is a build test. Use an isolated copy of the sources. Build both packages for a fresh workspace, for changes to message definitions and for every timing. After the full paired build, a subsequent `colcon build --packages-select s10_sdk_deploy --cmake-args -DBUILD_PLATFORM=arm` also asks the shared build graph to recheck the executable before installing it. This covers local application edits. The graph lives in the adjacent drdds build directory, which must remain available. For conventional separate builds, select `-DS10_JAZZY_WORKSPACE=OFF` in a fresh tree. See [the measurement notes](README.md) for the compact ROS endpoint adapter and its inter-process scope.

Run `cmake -P build-study/test-native-defaults.cmake` to test the selection rules without a ROS installation. For the full comparison, use separate empty workspaces named base and trial, then run `bash trial/build-study/measure.sh` from their common parent. It edits the two copies of the gains. The base uses aebe93a. The runtime comparisons use isolated loopback and synthetic inputs.

Rapid gain edits can produce two different executables within the same
second. The shared stage forces installation of this program and restores
the original CMake install environment immediately afterwards. Run
`python3 build-study/test-stage-install.py` to check matching timestamps,
permissions and manifest entries in a temporary fixture. The full comparison
also checks the actual installed bytes before and after the gain edit.

The separate application check runs after both the measurements and the
runtime checks. It reverts the two gains in the disposable trial workspace,
rebuilds only the app and verifies that both the object and the installed
program match their unedited copies. It also checks a second gain change
in the same build directory.

GNU Make checks the shared stage using a recursive make with the same
jobserver. This avoids a second explicit -j option inherited from
CMAKE_BUILD_PARALLEL_LEVEL. The application-only check fails on a
jobserver warning in either build.

## Input and mode feedback

In the shared Jazzy build, compile the gamepad JSON input independently
of Eigen. Only the controller and transport compile the feedback layout.
Each gamepad mode read calls the original getter via a small out-of-line
function built alongside the controller and the numerical parameters.
Use Eigen's Geometry and LU modules for the controller, including the same
quaternion and matrix inverse operations. Keep the normal Dense header
for standalone SDK consumers.

After both timings, run `bash trial/build-study/gamepad.sh` from the parent
of the two source trees. The fixture runs entirely in memory. It compares
the base, standalone candidate and split candidate for four keys in five
states, checking every result and each returned status. It also checks
two steering updates, including an omitted yaw field, and the absence of a
reply on a successful steering operation. It opens no network sockets.
The compiler dependency records from the timed program independently
check which files each group actually consumed. These checks do not
exercise a physical gamepad or measure network delivery.
