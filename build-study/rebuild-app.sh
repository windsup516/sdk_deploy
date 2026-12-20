#!/usr/bin/env bash
# Run only on the disposable trial copy after all timing and runtime checks.
set -eo pipefail
test -f /.dockerenv
test "$ROS_DISTRO" = jazzy
test "$(uname -m)" = aarch64
test -f full.policy/s10_gains.inc && test -f edit.policy/s10_gains.inc
test -x full.rl_deploy && test -s edit.gains.o
program=install/s10_sdk_deploy/lib/s10_sdk_deploy/rl_deploy
cp -p "$program" edit.rl_deploy
if cmp -s full.rl_deploy edit.rl_deploy; then exit 1; fi
export CCACHE_DISABLE=1 CMAKE_BUILD_PARALLEL_LEVEL=4 MAKEFLAGS=-j4 PYTHONHASHSEED=719
mapfile -t objects < <(find build -name s10_gains.cpp.o -type f)
test "${#objects[@]}" -eq 1
for target in full edit; do
    cp "$target.policy/s10_gains.inc" src/S10_sdk_deploy/run_policy/s10_gains.inc
    colcon build --packages-select s10_sdk_deploy --cmake-args -DBUILD_PLATFORM=arm \
        2>&1 | tee "$target.app-build.log"
    if grep -Ei 'warning: .*jobserver' "$target.app-build.log"; then
        echo "Recursive Make lost its parent job pool" >&2
        exit 1
    fi
    cmp "$target.gains.o" "${objects[0]}"
    cmp "$target.rl_deploy" build/drdds/s10-stage/rl_deploy
    cmp "$target.rl_deploy" "$program"
    echo "PASS app-only $target: gain object, linked and installed executable match"
done
