# Split template compilation without changing the five S10 subscriptions

Experiment only. **Not a superseding award application.** OpenAI Codex assisted with
the implementation and checks. The [previous two unpartitioned builds](../s10-results/original-dds-09f47f1)
took just over 54% of baseline for a clean build; they did not meet the target.

The same unedited SDK interface headers still call the five typed Jazzy
`Node::create_subscription` overloads and one `create_publisher`, using their
original callbacks, queue depths and default arguments. Only the compilation
boundary moves: an explicit instantiation declaration is visible before the
headers in the transport unity unit. Separate objects provide explicit
instantiation **definitions**, not specializations, of the same C++ functions.
No prebuilt application object enters the measurement. No Message, QoS,
callback, transport, allocator, compiler setting or device is substituted.

- `typed/telemetry.cpp`: joint data and IMU.
- `typed/auxiliary.cpp`: battery status and steering.
- `typed/commands.cpp`: string keys.
- The publisher and the actual callbacks remain in the transport unity unit.

All objects share the same Make jobserver and flags. Extra template units can
reduce the longest single compile at the cost of more CPU work and memory.
Wall time must be measured, not inferred from the partition count.

## Checks

Use the [same clean and incremental comparison](ORIGINAL-DDS.md) on a native
ARM64 Linux machine. The container needs binutils (`nm`). In addition to header
identity, compiler dependencies, gain edits, file inventories and the installed
state-machine test, the harness inspects each object. It checks that the
transport unit requires the five factories and that each is provided in its
intended group. Run `python3 -B build-study/test_partitions.py` to check the
rejection cases without a ROS installation.

`S10_PARTITION_TYPED` defaults on in the native Jazzy batch path. For a local
diagnostic build one may disable it with `-DS10_PARTITION_TYPED=OFF`. The
partition-specific audit will (intentionally) not accept such a build. The
previous study commit still contains the corresponding unpartitioned test.
The older submission branch, timings and interface implementation are not
modified here. Neither QEMU nor an S10 robot is used by this cloud job.
