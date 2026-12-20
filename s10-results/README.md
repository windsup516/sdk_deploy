# 山猫 S10 SDK 构建对照与板端复测申请

对应[云深处开源悬赏 2](https://developer.deeprobotics.cn/community/t/337)。本报告记录一轮完整通过构建与功能检查的原生 ARM64 容器对照。S10 同机验收及长期运行待官方协测。实现、测量与文档使用 OpenAI Codex 辅助。

| 场景 | 原版 | 优化版 | 耗时比 | 本次对应上限 |
| --- | ---: | ---: | ---: | ---: |
| 全量，空构建目录 | 34.714 s | 6.824 s | 19.657% | 6.943 s |
| 仅改四条腿的第一轴 kp、kd | 22.489 s | 0.566 s | 2.516% | 2.249 s |

[基线 aebe93a](https://github.com/DeepRoboticsLab/sdk_deploy/tree/aebe93a7db39ecfec01af40ba269b8456b733d94) · [参测版 c0bcb4a](https://github.com/windsup516/sdk_deploy/tree/c0bcb4a256bc608a43154bc9487a3bc41d2dcf36) · [本次执行](https://github.com/windsup516/sdk_deploy/actions/runs/50604199673) · [控制台摘录，含两组增量重编译记录](50604199673.txt) · [脚本及各选项说明](https://github.com/windsup516/sdk_deploy/tree/c0bcb4a256bc608a43154bc9487a3bc41d2dcf36/build-study)

## 做了哪些改动

- 将增益常量移入轻量编译单元。改参时，原版重编译 `main.cpp.o` 并链接，优化版重编译 `s10_gains.cpp.o` 并链接。运行时仍由同一策略推理路径读取这些值。
- 让消息生成和主程序编译共用四路 Make 作业池，先调度不依赖消息的部分。应用包仍负责注册和安装程序。使用共享构建时，每次都要构建两个包，不能只构建应用包。
- 根据消息类型依赖合并生成代码的编译单元。保留原生成器、消息、服务和 Python 扩展。复用本次构建产生的 IDL 语法树及进程内模板词法结果，模板仍按每个类型执行。磁盘中间文件仅位于构建目录。
- 针对 Jazzy 默认跨进程 ROS 通信，集中实例化收发接口，保留五类订阅、消息类型、队列深度和默认回调组。显式启用进程内通信的部署仍应使用常规端点。
- 两边的应用均为 GCC 13.3.0、GNU C++17、`-O3 -DNDEBUG -w -fPIC`，CMake 3.28.3。未修改模型、第三方依赖、消息或服务定义。无预置对象文件或预生成消息。

## 从空目录复现

需要原生 Linux ARM64、Docker、Git 和 Bash。在空目录执行以下命令，两个源码副本均为一次性工作区。计时脚本会改动副本中的增益文件。

```bash
set -euo pipefail
git clone --single-branch --branch s10/jazzy-build https://github.com/windsup516/sdk_deploy.git source
base=aebe93a7db39ecfec01af40ba269b8456b733d94
trial=c0bcb4a256bc608a43154bc9487a3bc41d2dcf36
mkdir base trial
git -C source archive "$base" | tar -xf - -C base
git -C source archive "$trial" | tar -xf - -C trial
image=ros@sha256:72ddfbf080e5aa3f12270626523dbfd8f38a2becb494ef19d40850196bf33adb
docker pull "$image"
docker run --rm --network none --cpus 4 -v "$PWD/base:/work/base" -v "$PWD/trial:/work/trial" -w /work \
  "$image" bash trial/build-study/measure.sh 2>&1 | tee measure.log
```

如本机已检出参测版，直接用它代替 `source`。在板端原生 Jazzy 环境，可先加载 ROS 环境，再从 `base` 和 `trial` 的共同父目录执行 `bash trial/build-study/measure.sh`。比较脚本不启动执行器。原生版须具备镜像内同等的生成器与依赖，驱动和硬件运行请由官方团队另行复核。

每个工作区的两次计时都使用以下环境和命令。原版不识别的额外 CMake 选项不会改变原版源码的构建路径。

```bash
export CCACHE_DISABLE=1 CMAKE_BUILD_PARALLEL_LEVEL=4 MAKEFLAGS=-j4 PYTHONHASHSEED=719
colcon build --packages-up-to s10_sdk_deploy --cmake-args -DBUILD_PLATFORM=arm \
  -DS10_OVERLAP=ON -DS10_COMPACT_ENDPOINTS=ON -DS10_BATCH_GENERATED=ON \
  -DS10_PARALLEL_IDL=ON -DS10_STAGE_LINK=ON -DS10_SHARE_PARSE=ON \
  -DS10_NATIVE_CONFIG=ON -DS10_TEMPLATE_SCAN=ON
```

计时从启动 colcon 到进程退出，包含配置、编译、链接和安装。顺序为原版全量、原版改参、优化版全量、优化版改参。两边均禁用 ccache，各自保留自己的增量构建树，未清除内核文件页缓存。两边固定相同的 Python 集合遍历种子，避免 Jazzy C 模板对同一组头文件产生不同的包含顺序。全量比例距离上限约 0.34 个百分点，建议交替顺序重复测试。

## 结果如何核对

1. 分别查阅 `base` 和 `trial` 的 `full.log`、`edit.log`、`*.seconds` 和 `log/latest_build/{drdds,s10_sdk_deploy}/stdout.log`。全量目录必须从空开始，改参时保留构建目录。脚本在原版的 `run_policy/s10_policy_runner.hpp` 与优化版的 `run_policy/s10_gains.inc` 各做两次等价替换，`80,80,80,0` 变为 `81,80,80,0`，`2,2,2,0.8` 变为 `2.25,2,2,0.8`。
2. 本次两个包的安装文件清单一致，其中 drdds 有 578 个文件。545 份生成源码与描述、371 份已安装开发文件逐字节一致，11 个动态库中 907 个导出的 C 函数名称一致。解析实际安装程序的库路径，检查本工作区的消息库、ONNX Runtime 和程序副本。
3. 29 份消息样本在两个方向都可解码，字段值相同。3 份样本的原始序列化字节有差异，偏移见日志。此项不主张所有字节相同。
4. 原版与优化版的全量和改参共四组，每组 224 次真实 ONNX 推理，检查 16 个关节的增益和 5 列输出。每对同参轨迹逐字节一致，改参后轨迹发生改变。策略稳定后第一轴增益从 80/2 变到 81/2.25。
5. [另两组隔离 ROS 回环的执行步骤](https://github.com/windsup516/sdk_deploy/blob/c0bcb4a256bc608a43154bc9487a3bc41d2dcf36/.github/workflows/s10-compare.yml)采用独立测试程序与低速控制测试夹具，各 1,274 次推理，核对 560 个字段、112 个控制字，最大绝对误差 1.95 × 10⁻⁷。此项不计入编译耗时，也不等于完整主程序或实机验收。

## 待官方核对

请在同一台 S10 上确认实际 ROS 发行版与镜像条件，固定工具链、并行度和缓存条件，分组复测两项耗时。再核对安装版键盘、手柄及 DDS 通道，策略增益生效情况和长时间运行表现。未在实物设备上运行本测试。
