# S10 编译对照：恢复原厂 DDS 后，哪项仍达标？

**全量未达标，改参达标。** 这是一次消融实验，不是新的领奖版本。正式申请 [#409](https://developer.deeprobotics.cn/community/t/409/5) 的控制代码仍为 [6e4fd03](https://github.com/windsup516/sdk_deploy/tree/6e4fd03959b7d525111e8de5311919daa6e00d8e)。[悬赏 #337](https://developer.deeprobotics.cn/community/t/337) 的计时上限为原厂的 20% 和 10%。

## 同一台 ARM64 Linux 运行器，两次从空目录开始

- [完整运行记录](https://github.com/windsup516/sdk_deploy/actions/runs/51029690387) · [对照提交 09f47f1](https://github.com/windsup516/sdk_deploy/tree/09f47f192d64de7163923ee14c3e5f9ca74ef70a) · [构建方法](../../build-study/ORIGINAL-DDS.md)
- 同一个 ROS 2 Jazzy 容器镜像（ros@sha256:72ddfbf080e5aa3f12270626523dbfd8f38a2becb494ef19d40850196bf33adb）、CPU 限额 4、Make 并行 4、关闭编译缓存。计入配置、生成、编译、链接和安装。原厂为 aebe93a。用时单位为秒，比例从未取整的日志复算。
- 两个顺序各用两个新目录，改参在各自的全量构建后进行。每套修改均为相同的 kp、kd 数值变动。

| 顺序 | 原厂全量 | 恢复 DDS 后全量 | 占比 | 原厂改参 | 恢复 DDS 后改参 | 占比 |
|---|---:|---:|---:|---:|---:|---:|
| 原厂先 | 56.915 | 30.814 | 54.141% | 38.414 | 1.241 | 3.231% |
| 对照版先 | 57.157 | 31.127 | 54.460% | 36.952 | 1.196 | 3.236% |

## 具体恢复了什么

在对照分支，去掉了此前增加的紧凑收发适配器。每轮计时前对下面五个头文件与原厂逐字节比较，在计时后检查实际编译产生的依赖文件，确认包含原版硬件与 DDS 命令接口、rclcpp 的订阅和发布模板，且未使用紧凑收发对象。

- interface/robot/hardware/dds_interface.hpp
- interface/robot/hardware/s10_interface.hpp
- interface/robot/robot_interface.h
- interface/user_command/dds_command_interface.hpp
- state_machine/state_machine_base.h

保留组件拆分、参数对象、生成文件分组与共享工作区等改动，未把整个工程退回原厂。对照程序仍使用原生的逐类型订阅和发布接口。两轮各四个安装程序在隔离回环中执行了状态机。增益 80 / 2 和改参后的 81 / 2.25 均已核对。每轮每档比较 960 个稳态字段，四次比较最大绝对差均为 0。

**证据边界。** [6e4fd03 的六组计时](https://github.com/windsup516/sdk_deploy/tree/89ddc42b83ba041d6a91c528dc4c580b37ff0774/s10-results/arm64-6e4fd03) 为另几次运行，不能把两次运行的秒数直接相减归因于某一个文件。该方案在原生 ARM64 Jazzy 构建路径下用 rclcpp 的基类共享收发逻辑，覆盖 SDK 默认的进程间传输，不支持显式进程内模式。原厂逐类型接口的对照版不能借用紧凑版的计时。相同稳态字段、同一组回调或原路径数量，都不足以证明编译量、所有运行行为或硬件实时性等价。未在 S10 真机上复测。

## 复核

在本目录运行以下命令（Python 3.8+；获取完整日志需 GitHub CLI 及日志访问权限）。前三行只使用本地摘录；后两行可用原始公开日志复核。完整日志检查检出提交和镜像标识，摘录仅检查测量记录，不独立证明来源。

~~~sh
python3 -B test_native.py selected.txt
python3 -B audit_native.py selected.txt | diff -u native.json -
shasum -a 256 -c SHA256SUMS
log=$(mktemp)
gh run view 51029690387 --attempt 1 -R windsup516/sdk_deploy --log > "$log" && python3 -B audit_native.py "$log" | diff -u native.json -
~~~

开发、运行和说明由 OpenAI Codex 协助完成。
