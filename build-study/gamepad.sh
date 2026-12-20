#!/usr/bin/env bash
# Run outside the timings from the parent of the base and trial trees.
set -eo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for mode in base standalone split; do
    case $mode in
        base) src=base/src/S10_sdk_deploy ;;
        *) src=trial/src/S10_sdk_deploy ;;
    esac
    fix=trial/build-study/check_gamepad.cpp
    common=(-std=c++17 -O2 -pthread -I"$src/include/types" -I"$src/include/utils"
            -I"$src/interface/network" -I"$src/interface/user_command" -I"$src/third_party/eigen")
    extra=()
    objects=()
    if [[ "$mode" = split ]]; then
        extra=(-DS10_GAMEPAD_INPUT=1)
        c++ "${common[@]}" -DS10_CONTROL_MATH=1 -c "$src/cmake/overlap/feedback.cpp" -o "$tmp/feedback.o"
        objects=("$tmp/feedback.o")
    fi
    c++ "${common[@]}" "${extra[@]}" -MD -MF "$tmp/$mode.d" -c "$fix" -o "$tmp/$mode.o"
    if [[ "$mode" = split ]] && grep -q '/Eigen/' "$tmp/$mode.d"; then
        echo "Gamepad unexpectedly depends on Eigen" >&2
        exit 1
    fi
    c++ "${common[@]}" -DINPUT_TEST_DRIVER=1 "$fix" "$tmp/$mode.o" "${objects[@]}" -o "$tmp/$mode"
    "$tmp/$mode" > "$tmp/$mode.log"
    grep -E '^(mode |PASS gamepad )' "$tmp/$mode.log" > "$tmp/$mode.txt"
    diff -u "$tmp/base.txt" "$tmp/$mode.txt"
    echo "$mode $(tail -1 "$tmp/$mode.txt")"
done
