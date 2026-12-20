#!/usr/bin/env bash
set -eo pipefail
# Untimed, separate build tree for the slowest configure operations.
p=$(mktemp -d)
cmake -S trial/src/drdds -B "$p/build" \
  --profiling-format=google-trace --profiling-output="$p/configure.json" \
  -DCMAKE_INSTALL_PREFIX="$p/install" -DBUILD_PLATFORM="$ARCH" \
  -DS10_OVERLAP=ON -DS10_COMPACT_ENDPOINTS=ON -DS10_BATCH_GENERATED=ON \
  -DS10_PARALLEL_IDL=ON -DS10_STAGE_LINK=ON -DS10_SHARE_PARSE=ON -DS10_NATIVE_CONFIG=ON -DS10_TEMPLATE_SCAN=ON \
  > "$p/configure.log"
python3 trial/build-study/profile.py "$p/configure.json"
