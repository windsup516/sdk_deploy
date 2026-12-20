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
        python3 "$root/trial/build-study/check_messages.py" write "$root/$dir.cdr"
        ldd install/s10_sdk_deploy/lib/s10_sdk_deploy/rl_deploy > bindings.txt
        if grep 'not found' bindings.txt; then exit 1; fi
        grep -F "libdrdds__rosidl_typesupport_cpp.so => $PWD/install/drdds/lib/" bindings.txt
        grep -F "libonnxruntime.so" bindings.txt | grep -F "$ort/lib/"
        if grep -F "$PWD/build/" bindings.txt; then exit 1; fi
        awk '$2 == "=>" {print $1}' bindings.txt | LC_ALL=C sort -u > linked-libraries.txt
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
diff -u base/linked-libraries.txt trial/linked-libraries.txt
# Transport bytes can contain alignment padding. Verify every field after
# decoding the other build's bytes and report byte-level deltas separately.
for pair in "base trial" "trial base"; do
    read -r reader writer <<< "$pair"
    (
        cd "$root/$reader"
        source install/setup.bash
        python3 "$root/trial/build-study/check_messages.py" read "$root/$writer.cdr"
    )
done
python3 - <<'PYDELTA'
from pathlib import Path
for f in sorted(Path("base.cdr").glob("*.cdr")):
    a,b=f.read_bytes(),(Path("trial.cdr")/f.name).read_bytes()
    if len(a)!=len(b):
        raise RuntimeError("Encoded size differs: "+f.name)
    if a!=b:
        print("Byte offsets with the same decoded fields:", f.name, [i for i,(m,n) in enumerate(zip(a,b)) if m!=n])
PYDELTA
for kind in full edit; do cmp "base/$kind.trace" "trial/$kind.trace"; done
if cmp -s trial/full.trace trial/edit.trace; then exit 1; fi
python3 "$root/trial/build-study/exports.py"
echo "PASS: decoded ROS fields and corresponding ONNX outputs (full and edit) agree."
