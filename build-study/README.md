> **Original DDS comparison only.** This experimental branch is not the timed 6e4fd03 submission.
> No new hardware or speed claim is made here. Both protected comparisons use fresh trees and the
> original application endpoints. See [the test protocol](ORIGINAL-DDS.md). Older compact-adapter
> instructions below describe the historical branch, not a supported option in this checkout.

# S10 SDK build measurements

Work in progress for [Deep Robotics open challenge 2](https://developer.deeprobotics.cn/community/t/337).
Based on the unmodified upstream revision aebe93a7db39ecfec01af40ba269b8456b733d94.
Implementation and measurements assisted by OpenAI Codex.

The benchmark compares the same colcon command on two clean trees, then edits the first kp and kd of each leg and rebuilds each without cleaning. It operates on disposable copies only. Timing is measured through process exit, including installation. The public CI runner is native arm64, not an S10. Runtime behavior, hardware timings and prize eligibility remain unverified.

See [the current native ARM command](NATIVE.md) for the paired Jazzy
build, including the extra dependency check for application-only rebuilds.
The options below document the individual experiments. In the default
paired ARM workspace they are selected as a group.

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

Use `--packages-up-to` for every overlapped build without stage linking.
With stage linking, a later local app edit also checks the first stage. One workspace must use the same toolchain, platform and profile.

The comparison workflow also runs a separate, untimed loopback check of the
[public low-speed controller](https://github.com/windsup516/s10-precision-gait/tree/28fa8ddd0764c96b6cb03316a9b4e83d0157d804/tests/ros).
That check uses a fresh copy of upstream aebe93a and its original ROS interfaces.
It does not use either benchmark workspace. Results for that fixture cannot
establish that the new compilation layout passed a live transport test.

## Shared Jazzy receiver

On ROS 2 Jazzy, a second opt-in build uses
`-DS10_OVERLAP=ON -DS10_COMPACT_ENDPOINTS=ON`. The native Jazzy ARM workspace selects both switches. They are off
by default for other configurations. Build the entire workspace, including drdds. Each of the five
subscriptions still allocates its own generated C++ type, supplies its type
support handle and invokes its original callback. The one shared receiver
accepts native ROS messages directly from the executor. The sender passes
each generated JointsDataCmd to rcl_publish. The adapter keeps the S10
node's depth of 10, event callbacks and default callback group. It assumes
the SDK's normal inter-process node configuration. A node explicitly set
to intra-process delivery needs the ordinary typed build.

The additional verification step compiles the same external loopback
fixture against the candidate interface headers and links the exact
executor object from the measured workspace. Dependency and linker
checks guard against a fallback to the stock implementation. This step
uses a new isolated ROS domain with the network disabled and no host
devices. The fixture's controller is the separate opt-in gait project.
The main performance experiment still runs inference checks against
both stock and modified gains without that overlay. These tests do not
measure real-time scheduling or behavior on a physical robot.

## Ordered ROSIDL units

For the current Jazzy comparison add `-DS10_BATCH_GENERATED=ON` to both
commands above, together with the overlap and compact endpoint switches.
The regular generator still produces every type. Place children before
parents in each C++ support library so a member's specialization is visible
before it is used. The 21 Python converters share one C unit. The C type
descriptions and the three separate Python module entry points keep
their original linkage. The same Make pool builds the controller with its numerical parameters,
an independent gamepad input and the two transport sources. No generated
code is checked in.

## Earlier Python generation and C description compilation

The Jazzy workflow additionally passes `-DS10_PARALLEL_IDL=ON`. The build
tree uses the installed Python generator with its input, template and
type description dependencies. Its output can be prepared before the
unrelated C++ libraries finish linking. The Python module link edges are
unchanged. The C compiler includes all the original description files in
one translation unit with private names separated by short-lived macros.
The installed files and exported C functions are checked after timing.
The ROS installation and generated source files are never edited.

## Optional early link

With the complete native workspace use all four options above plus
`-DS10_STAGE_LINK=ON`. Link the application in the same build tree as
the local ROSIDL targets. Keep the package index and program installation
in s10_sdk_deploy. The final colcon step does not select a second compiler
or repeat the lookup of the C++ graph. Run both packages together on each
edit. The comparison checks both install manifests, the measured binary
against its installed copy, and the libraries resolved after sourcing
each workspace, including the local ONNX Runtime and drdds paths.

## One IDL parse for multiple generators

Add `-DS10_SHARE_PARSE=ON` to the complete Jazzy command. The description
generator already parses each IDL. It now writes the Lark token and rule
tree as JSON to the build directory. The remaining official Jazzy
generators reconstruct their own copies only for identical input text
and grammar. They run their usual declaration extraction and templates.
A missing intermediate or changed input falls back to the regular parser.
Deleting the build directory removes every intermediate. No generator
entry point in the ROS installation is edited.

The verification includes the JSON type descriptions as well as the
installed C/C++ headers, IDL, Python and Rust sources. Generation counts
are printed in the comparison log alongside the target timestamps.

## Native configuration

Pass `-DS10_NATIVE_CONFIG=ON` on native Jazzy Linux with CMake 3.20 or
newer. The unversioned interpreter-only lookup reuses the existing Python
target if it matches the resolved executable. Requests for Python development
files, NumPy or a specific version still call CMake's own finder. Ordinary
absolute dependency filenames use CMake's built-in path normalization.
The opt-in configuration profiler uses a separate directory after all
measurements and functional comparisons.

## Template tokenization

`-DS10_TEMPLATE_SCAN=ON` with shared IDL parsing lets each Jazzy generator
scan an identical complete EmPy 3.3.4 string once per process. It keeps
template tokens in memory. An in-memory LRU also holds at most 512 compiled Python expressions and
statement blocks for one invocation of EmPy 3.3.4. The keys contain the
exact Python source and compilation mode, the cache contains no template
output, and each execution uses its own current globals and locals.
The interpreter still runs all tokens per
message, including conditions and embedded expressions. Other versions
keep their stock scanner. The comparison now reads both trees of generated
sources, including implementation files that are never installed, and
stops on any difference.

The Jazzy C `idl__type_support.c.em` and `full__description.c.em` templates
iterate Python sets to emit includes. Use the same `PYTHONHASHSEED=719` in
both workspaces for this comparison. The generated sources are checked
byte for byte without sorting, filtering lines or rewriting any output.
This environment variable is scoped to the benchmark.

## Installed program test

After the timing run, keep the same absolute paths in a new container.
From the parent of the two measured trees, originally mounted at /work, run

```sh
docker run --rm --network none --cap-drop=ALL --cpus 4 \
  -v "$PWD:/work:ro" -w /work ros:jazzy-ros-base bash trial/build-study/installed.sh
```

Never run this harness on a robot or on a connected network. The Python
driver checks container and network isolation. It feeds synthetic joint,
IMU and battery readings over loopback in four separate ROS domains.
It supplies the stock keyboard inputs through a pseudo-terminal, checks the
idle → stand → policy → damping sequence and requests shutdown. The full
program is a verified byte-for-byte copy taken just before the edit. The
edited program is launched from the actual install path. Both use their own
workspace's installed message libraries. Paired traces include twelve
consecutive steady policy frames with 16 joints and five fields per joint.
This is an application test with fixed telemetry, not a dynamics simulation.

## Checking order effects

Pass `-e S10_ORDER=trial-first` to the timing container to build the
candidate and its edit before the baseline. A commit containing
`[order-check]` in its message requests both orders for the public
comparison. The second pair uses the same runner, image, four jobs and
absolute paths, in a new container with two new clean workspaces. Both
sets include configuration through installation and both run the full
application test. The separate gait overlay runs once. These tests control
for order without purging the host page cache.
