#!/usr/bin/env bash
# Run from a fresh parent containing separate, disposable base and trial trees.
set -eo pipefail
root=$PWD
test -d base/src/drdds && test -d trial/src/drdds || exit 2
for dir in base trial; do
    for sub in build install log; do
        if test -e "$dir/$sub"; then echo "not a clean workspace: $dir/$sub"; exit 2; fi
    done
done
diff -qr base/src/drdds/msg trial/src/drdds/msg
diff -qr base/src/drdds/srv trial/src/drdds/srv
diff -qr base/src/S10_sdk_deploy/third_party trial/src/S10_sdk_deploy/third_party
diff -qr base/src/S10_sdk_deploy/policy trial/src/S10_sdk_deploy/policy
uname -m
nproc
cmake --version
c++ --version
echo "ROS $ROS_DISTRO"
command -v colcon
# Jazzy C support/description templates iterate a set of header names.
# Give both trees the same order. Keep the byte-for-byte source check.
export PYTHONHASHSEED=719
echo "Common generator PYTHONHASHSEED=$PYTHONHASHSEED"
export CCACHE_DISABLE=1 CMAKE_BUILD_PARALLEL_LEVEL=4 MAKEFLAGS=-j4
export COLCON_LOG_LEVEL=info
case "$(uname -m)" in
    aarch64) export ARCH=arm;;
    x86_64) export ARCH=x86;;
    *) exit 2;;
esac
case "${S10_ORDER:-base-first}" in
    base-first) order=(base trial) ;;
    trial-first) order=(trial base) ;;
    *) echo "S10_ORDER must be base-first or trial-first"; exit 2 ;;
esac
extra=()
if [ "$ARCH" != arm ]; then
    extra=(-DS10_OVERLAP=ON -DS10_COMPACT_ENDPOINTS=ON -DS10_BATCH_GENERATED=ON
           -DS10_PARALLEL_IDL=ON -DS10_STAGE_LINK=ON -DS10_SHARE_PARSE=ON
           -DS10_NATIVE_CONFIG=ON -DS10_TEMPLATE_SCAN=ON)
fi
echo "Workspace order: ${order[*]}"
for dir in "${order[@]}"; do
    cd "$root/$dir"
    for kind in full edit; do
        echo "=== $dir $kind ==="
        if test "$kind" = edit; then
            python3 "$root/trial/build-study/change.py"
        fi
        python3 "$root/trial/build-study/timed.py" "$kind" \
            colcon build --packages-up-to s10_sdk_deploy --cmake-args "-DBUILD_PLATFORM=$ARCH" "${extra[@]}"
        test -x install/s10_sdk_deploy/lib/s10_sdk_deploy/rl_deploy
        # Retain a byte-identical copy before the edit replaces the installed
        # program. All runtime checks take place after the timings.
        if test "$kind" = full; then
            installed=install/s10_sdk_deploy/lib/s10_sdk_deploy/rl_deploy
            cp -p "$installed" full.rl_deploy
            cmp full.rl_deploy "$installed"
            sha256sum "$installed" full.rl_deploy
        fi
        cp -R src/S10_sdk_deploy/run_policy "$kind.policy"
        if [ "$dir" = trial ]; then
            if [ "$ARCH" = arm ] && [ "$kind" = full ]; then
                grep -F 'Completed all six Jazzy type support generators' log/latest_build/drdds/stdout.log
                grep -F 'S10 native ARM workspace selected' log/latest_build/drdds/stdout.log
                grep -F 'Installing the S10 native ARM workspace build' log/latest_build/s10_sdk_deploy/stdout.log
            fi
            if [ "$kind" = edit ] && grep -Fq 'Completed all six Jazzy type support generators' log/latest_build/drdds/stdout.log; then
                echo 'Gain edit unexpectedly regenerated type support'
                exit 1
            fi
            mapfile -t gains < <(find build -name s10_gains.cpp.o -type f)
            test "${#gains[@]}" -eq 1
            cp "${gains[0]}" "$kind.gains.o"
            cmp build/drdds/s10-stage/rl_deploy install/s10_sdk_deploy/lib/s10_sdk_deploy/rl_deploy
            echo 'Matched installed executable to the shared build'
        fi
        find install/s10_sdk_deploy -type f -printf '%P\n' | LC_ALL=C sort > "$kind.app-files.txt"
        find install/drdds -type f -printf '%P\n' | LC_ALL=C sort > "$kind.files.txt"
        echo "Installed files: $(wc -l < "$kind.files.txt")"
        grep -h -E 'Building (C|CXX)|Linking |Generating |Built target' log/latest_build/{drdds,s10_sdk_deploy}/stdout.log | tail -28 || true
        if test "$kind" = full; then
            if [ "$dir" = trial ]; then
                grep -E 'Building C|Generating |Linking C|Configuring done|Generating done' log/latest_build/drdds/streams.log | cut -c1-190 || true
            fi
            find build/drdds -name 'unity*' -type f -not -name '*.o*' -print
            # Time stamps provide a timeline without installing a compiler wrapper.
            grep -hE 'Grouped .* generated sources|Jazzy IDL |Jazzy EmPy |Sharing Jazzy IDL syntax trees' log/latest_build/drdds/stdout.log || true
            find build -type f \( -name '*.so' -o -name '*.o' -o -name 'Makefile' -o -name 'battery_data.hpp' -o -name '_battery_data_s.c' -o -name 'battery_data__functions.c' -o -name 'battery_data__type_support.cpp' -o -name 'BatteryData.json' -o -name 'BatteryData.idl' -o -name 'rl_deploy' \) -printf '%T+ %P\n' | sort
            find build -name flags.make -path '*s10_transport.dir*' -exec grep 'CXX_FLAGS' {} \;
            find build -name flags.make -path '*rl_deploy.dir*' -exec grep 'CXX_FLAGS' {} \;
            find build/drdds -name 'flags.make' | sort | head -24
        fi
    done
done
cd "$root"
diff -u base/full.app-files.txt trial/full.app-files.txt
diff -u base/edit.app-files.txt trial/edit.app-files.txt
diff -u base/full.files.txt trial/full.files.txt
diff -u base/edit.files.txt trial/edit.files.txt
python3 - <<'PY'
from pathlib import Path
for k in ("full", "edit"):
    a,b=[float(Path(path, k+".seconds").read_text()) for path in ("base","trial")]
    print(f"{k}: {a:.3f} -> {b:.3f} s, ratio {b/a:.3%}")
PY
bash trial/build-study/check.sh
if [ "$ARCH" = arm ]; then
    python3 trial/build-study/check_parts.py trial/build/drdds/s10-stage
fi
if [ "${S10_PROFILE_CONFIG:-0}" = 1 ]; then
    bash trial/build-study/profile.sh
fi
