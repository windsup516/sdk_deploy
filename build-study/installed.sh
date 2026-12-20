#!/usr/bin/env bash
# Run ONLY in a fresh Docker container with no network or host devices.
set -eo pipefail
test -f /.dockerenv
test "$(ls /sys/class/net)" = lo
test "$ROS_DISTRO" = jazzy
export ROS_LOCALHOST_ONLY=1 PYTHONDONTWRITEBYTECODE=1
output=$(mktemp -d)
root=$PWD
domain=80
for tree in base trial; do
    for kind in full edit; do
        domain=$((domain + 1))
        (
            cd "$root/$tree"
            source install/setup.bash
            export ROS_DOMAIN_ID=$domain
            program=install/s10_sdk_deploy/lib/s10_sdk_deploy/rl_deploy
            if [ "$kind" = full ]; then program=full.rl_deploy; fi
            test -x "$program"
            sha256sum "$program"
            echo "Installed smoke test: $tree $kind"
            timeout -k 5 50 python3 -u "$root/trial/build-study/installed.py" \
                "$program" "$kind" "$output/$tree-$kind.json"
        )
    done
done
python3 trial/build-study/installed.py compare "$output"
