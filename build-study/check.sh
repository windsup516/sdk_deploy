#!/usr/bin/env bash
# Run from the parent folder AFTER both measured pairs have exited.
set -eo pipefail
root=$PWD
for dir in base trial; do
    cd "$root/$dir"
    package="$PWD/src/S10_sdk_deploy"
    ort="$package/third_party/onnxruntime/$ARCH"
    (
        source install/setup.bash
        python3 "$root/trial/build-study/check_messages.py" > messages.txt
        wc -l messages.txt
        ldd install/s10_sdk_deploy/lib/s10_sdk_deploy/rl_deploy > bindings.txt
        if grep 'not found' bindings.txt; then exit 1; fi
    )
    for kind in full edit; do
        echo "Offline inference: $dir $kind"
        args=()
        if [ "$dir" = trial ]; then
            args+=(-DS10_SEPARATE_GAINS=1 "$kind.gains.o")
        fi
        c++ -std=gnu++17 -O3 -DNDEBUG -fPIC -w -pthread \
            -I"$kind.policy" -I"$package/include/types" -I"$package/include/utils" \
            -I"$package/third_party/eigen" -I"$ort/include" "$root/trial/build-study/check_policy.cpp" "${args[@]}" \
            -L"$ort/lib" -Wl,-rpath,"$ort/lib" -lonnxruntime -o "$kind-check"
        "./$kind-check" "$package/policy/policy.onnx" "$kind" "$kind.trace"
        test "$(wc -c < "$kind.trace")" -eq 71680
        sha256sum "$kind.trace"
    done
done
cd "$root"
diff -u base/messages.txt trial/messages.txt
for kind in full edit; do cmp "base/$kind.trace" "trial/$kind.trace"; done
if cmp -s trial/full.trace trial/edit.trace; then exit 1; fi
echo "PASS: serialized ROS messages and corresponding ONNX outputs (full and edit) agree."
