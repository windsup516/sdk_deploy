#!/usr/bin/env bash
# Runs after the timed build, in a new network-isolated container.
set -eo pipefail
test -f /.dockerenv
test "$(ls /sys/class/net)" = lo
test "$ROS_DISTRO" = jazzy
test "$(uname -m)" = aarch64
export ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=85
export CMAKE_BUILD_PARALLEL_LEVEL=4 MAKEFLAGS=-j4 CCACHE_DISABLE=1
project=/fixture/project
trial="$(mktemp -d)/ws"
python3 -B "$project/tools/overlay.py" /fixture/sdk "$trial"
cd "$trial"
src=src/S10_sdk_deploy
cp "$project"/tests/ros/fixture.{cpp,cmake} "$src/"
printf '\ninclude(fixture.cmake)\ninclude(/trial/build-study/compact-fixture.cmake)\n' >> "$src/CMakeLists.txt"
colcon build --packages-select drdds
source install/setup.bash
cmake -S "$src" -B test-build -DBUILD_PLATFORM=arm -DS10_PRECISION_GAIT=ON
cmake --build test-build --target s10_compact_fixture
obj=test-build/CMakeFiles/s10_compact_fixture.dir
grep -q 'S10_COMPACT_ENDPOINTS=1' "$obj/flags.make"
grep -q '/trial/build/drdds/s10-stage/CMakeFiles/s10_executor.dir/native_node.cpp.o' "$obj/link.txt"
for header in robot/s10_endpoints.hpp robot/hardware/dds_interface.hpp robot/hardware/s10_interface.hpp user_command/dds_command_interface.hpp; do
  grep -q "/trial/src/S10_sdk_deploy/interface/$header" "$obj/compact_fixture.cpp.o.d"
done
echo 'Candidate endpoint headers and measured executor object verified'
timeout 160 python3 -B -u "$project/tests/ros/loopback.py" test-build/s10_compact_fixture "$src/policy/policy.onnx"
