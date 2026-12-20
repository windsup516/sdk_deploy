# 山猫 S10 SDK 构建对照与板端复测申请

对应[云深处开源悬赏 2](https://developer.deeprobotics.cn/community/t/337)。本报告保留首版与复测实测值。当前申请版本为 [480dc8a](https://github.com/windsup516/sdk_deploy/tree/480dc8af83f1ebf69890a0d5fb6541739a735fc5)，见下文的同机交替顺序复测。S10 同机验收及长期运行待官方协测。实现、测量与文档使用 OpenAI Codex 辅助。

## 首版 c0bcb4a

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

## 同一份 SDK 源码的第二轮与程序启动测试

[执行记录](https://github.com/windsup516/sdk_deploy/actions/runs/50604480324) · [计时及输出摘录](50604480324.txt) · [测试脚本与重跑方式](https://github.com/windsup516/sdk_deploy/tree/7d718133ea7604601914721b2c5a8d8b6f35960c/build-study#installed-program-test) · [社区申请](https://developer.deeprobotics.cn/community/t/2-s10-sdk/409)

在另一台 ARM64 运行器用相同命令重测。全量 54.863 → 11.009 秒，占 20.066%，约超出 0.036 秒。改参 35.669 → 0.883 秒，占 2.476%。两轮中的全量结果分布在门槛两侧，尚未证明稳定达标。提交 7d71813 与首轮 c0bcb4a 的 `src` 目录无差异。第二轮在计时之外保留全量安装程序的逐字节副本，用于改参后的对比。

在上方复现步骤中将 `trial` 改成 `7d718133ea7604601914721b2c5a8d8b6f35960c`，执行后仅在断网、无设备映射的新容器中进行以下操作。挂载位置须与计时阶段一致。

```bash
docker run --rm --network none --cpus 4 --cap-drop=ALL \
  -v "$PWD/base:/work/base:ro" -v "$PWD/trial:/work/trial:ro" -w /work \
  "$image" bash trial/build-study/installed.sh
```

两个全量程序副本及两个改参安装程序均完成待机、起立、策略、阻尼和退出。四组分别使用独立的 ROS 域、伪终端键盘和合成关节、IMU、电池数据。每组记录 150 帧增益渐变和 12 帧稳定期输出。改参前后各对比 12 × 16 × 5 = 960 个字段，最大绝对差均为 0。四个第一轴增益实测从 80/2 变为 81/2.25。未连接机器人，未检查行走表现。

## 同机交替顺序复测，申请以 480dc8a 为更新版

[固定版本 480dc8a](https://github.com/windsup516/sdk_deploy/tree/480dc8af83f1ebf69890a0d5fb6541739a735fc5) · [两种顺序的完整运行](https://github.com/windsup516/sdk_deploy/actions/runs/50606299248) · [计时、改参及安装程序输出](50606299248.txt) · [改动对照](https://github.com/windsup516/sdk_deploy/compare/c0bcb4a256bc608a43154bc9487a3bc41d2dcf36...480dc8af83f1ebf69890a0d5fb6541739a735fc5)

首版第二轮全量比例超过 20%。更新版让 EmPy 3.3.4 在同一进程中复用模板表达式和语句的编译结果，每次仍按当前消息重新求值。复用仅在本次生成进程存活时有效。应用、消息定义、策略和编译优化等级沿用首版。[单独一轮 fabcfb3](https://github.com/windsup516/sdk_deploy/actions/runs/50605493518) 和更新版的 `src` 完全相同，见[该轮输出](50605493518.txt)。

| 运行与顺序 | 全量原版 → 优化版 | 占比 | 改参原版 → 优化版 | 占比 |
| --- | ---: | ---: | ---: | ---: |
| fabcfb3，原版先 | 55.210 → 10.852 s | 19.655% | 36.488 → 0.900 s | 2.467% |
| 480dc8a，原版先 | 54.903 → 10.855 s | 19.771% | 35.809 → 0.903 s | 2.521% |
| 480dc8a，优化版先 | 54.007 → 10.466 s | 19.378% | 35.021 → 0.888 s | 2.535% |

表中每行分别计时，百分比按未舍入数据计算。后两行使用同一台 ARM64 运行器、同一镜像和相同容器内路径，每次重新导出源码并使用空工作区。第二对在第一对构建和回环之后，主机页缓存沿用。全量最小余量约 0.126 秒，结果仍可能受板端 CPU、存储和调度影响。

三对结果均逐一核对 545 份生成源码及描述、371 份安装开发文件、907 个导出 C 函数名、578 项安装清单和 29 份双向解码样本。每对均有 3 份原始字节存在差异，解码字段相同。每对四组各完成 224 次 ONNX 推理。每对的四个安装程序都通过完整状态机检查，改参前后各比较 960 个稳态输出，最大绝对差均为 0。独立的两组各 1,274 次推理的低速控制回环每次工作流执行一次。实机结果仍待云深处团队确认。

### 重跑两种顺序

在含上文 `source` 仓库的目录，按以下命令使用独立目录。安装程序测试只在断网、无设备映射的容器内运行。保留每个目录的日志和增量构建产物。

```bash
set -euo pipefail
base=aebe93a7db39ecfec01af40ba269b8456b733d94
trial=480dc8af83f1ebf69890a0d5fb6541739a735fc5
image=ros@sha256:72ddfbf080e5aa3f12270626523dbfd8f38a2becb494ef19d40850196bf33adb
docker pull "$image"
for order in base-first trial-first; do
  mkdir "$order"
  mkdir "$order/base" "$order/trial"
  git -C source archive "$base" | tar -xf - -C "$order/base"
  git -C source archive "$trial" | tar -xf - -C "$order/trial"
  docker run --rm --network none --cpus 4 -e S10_ORDER="$order" \
    -v "$PWD/$order:/work" -w /work "$image" bash trial/build-study/measure.sh 2>&1 | tee "$order/measure.log"
  docker run --rm --network none --cpus 4 --cap-drop=ALL \
    -v "$PWD/$order:/work:ro" -w /work "$image" bash trial/build-study/installed.sh 2>&1 | tee "$order/installed.log"
done
```

首次计时容器另设 `S10_PROFILE_CONFIG=1`，用于计时后输出配置诊断。工作流还在两对之间单独跑了低速控制回环。详见[本次工作流](https://github.com/windsup516/sdk_deploy/blob/480dc8af83f1ebf69890a0d5fb6541739a735fc5/.github/workflows/s10-compare.yml)。

## 待官方核对

请在同一台 S10 上确认实际 ROS 发行版与镜像条件，固定工具链、并行度和缓存条件，分组复测两项耗时。再核对安装版键盘、手柄及 DDS 通道，策略增益生效情况和长时间运行表现。未在实物设备上运行本测试。
