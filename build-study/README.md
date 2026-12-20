# S10 SDK build measurements

Work in progress for [Deep Robotics open challenge 2](https://developer.deeprobotics.cn/community/t/337).
Based on the unmodified upstream revision aebe93a7db39ecfec01af40ba269b8456b733d94.
Implementation and measurements assisted by OpenAI Codex.

The benchmark compares the same colcon command on two clean trees, then edits the first kp and kd of each leg and rebuilds each without cleaning. It operates on disposable copies only. Timing is measured through process exit, including installation. The public CI runner is native arm64, not an S10. Runtime behavior, hardware timings and prize eligibility remain unverified.

## Shared job pool experiment

Run on a native, single-configuration build in a clean workspace with adjacent
`src/drdds` and `src/S10_sdk_deploy`. In a sourced ARM64 ROS 2 environment use

```sh
export CCACHE_DISABLE=1 CMAKE_BUILD_PARALLEL_LEVEL=4 MAKEFLAGS=-j4
colcon build --packages-up-to s10_sdk_deploy --cmake-args -DBUILD_PLATFORM=arm -DS10_OVERLAP=ON
```

The upstream tree ignores the extra switch. In the experiment Make compiles the
controller and gamepad during message generation and starts the two typed
transport units as soon as the C++ ROSIDL headers are ready. The drdds stage
uses the same job pool for those targets and its own generated code. An object
manifest stays in the build tree. The second package owns the gains, final
link and installation. Neither generated headers nor compiled inputs are
shipped ahead of time. The standard standalone package path remains available
with `-DS10_OVERLAP=OFF` in a fresh build tree.

Use `--packages-up-to` for every overlapped build, including edits. Building
only the second package would skip the compiler dependency checks for the
first stage. One workspace must use the same toolchain, platform and profile.

The comparison workflow also runs a separate, untimed loopback check of the
[public low-speed controller](https://github.com/windsup516/s10-precision-gait/tree/28fa8ddd0764c96b6cb03316a9b4e83d0157d804/tests/ros).
That check uses a fresh copy of upstream aebe93a and its original ROS interfaces.
It does not use either benchmark workspace. Results for that fixture cannot
establish that the new compilation layout passed a live transport test.
