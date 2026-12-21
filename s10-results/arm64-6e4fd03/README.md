# S10 编译复测 · ARM64 Jazzy · 6e4fd03

[申请 #409](https://developer.deeprobotics.cn/community/t/409) · [固定源码](https://github.com/windsup516/sdk_deploy/tree/6e4fd03959b7d525111e8de5311919daa6e00d8e) · [原始运行记录](https://github.com/windsup516/sdk_deploy/actions/runs/50630950862/attempts/1) · [计时与改参摘录](measurements.txt)

## 三次运行、六组计时

2026 年 12 月 21 日补测两次。继续申请实机复核的代码为 `6e4fd03`，保留 12 月 20 日的两组结果。三次都用相同的 GitHub Actions 工作流、提交和 ARM64 容器镜像。每次运行内在同一台机器上比较两个全新工作区，然后另建两个空工作区交换先后顺序。不同运行之间没有固定物理主机。第三次的两版绝对耗时都明显缩短，故每组只用自己的原厂基线计算比例。不合并不同主机的秒数。

| 运行 | 构建顺序 | 原厂全量 (s) | 改版全量 (s) | 全量占比 | 原厂改参 (s) | 改版改参 (s) | 改参占比 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 原厂先 | 55.543 | 10.288 | 18.523% | 36.164 | 1.034 | 2.858% |
| 1 | 优化版先 | 55.163 | 10.300 | 18.673% | 36.176 | 1.057 | 2.922% |
| 2 | 原厂先 | 56.281 | 10.419 | 18.513% | 36.140 | 1.007 | 2.786% |
| 2 | 优化版先 | 53.820 | 9.863 | 18.326% | 34.208 | 0.993 | 2.902% |
| 3 | 原厂先 | 34.599 | 6.564 | 18.973% | 22.542 | 0.663 | 2.943% |
| 3 | 优化版先 | 34.021 | 6.446 | 18.948% | 21.940 | 0.680 | 3.097% |

全量占比中位数 18.598%，范围 18.326%–18.973%。
改参占比中位数 2.912%，范围 2.786%–3.097%。

六组均在全量 20%、仅改 kp 和 kd 后 10% 的用时上限内。表中秒数保留三位小数，占比用原始秒数计算。每组均核过改参后实际重编的对象、两套增益、安装后稳态输出、生成代码及解码结果。六组的原始字节差异均出现在 RobotStatus.cdr 和 nonempty-status.cdr。所有运行均为云端原生 ARM64 测量，S10 板端耗时、控制延迟、实物手柄和实机行为仍待复核。

| 尝试 | 完整日志 | 可离线复核的摘录 |
|---|---|---|
| 1 | [12 月 20 日](https://github.com/windsup516/sdk_deploy/actions/runs/50630950862/attempts/1) | [原始摘录](measurements.txt) |
| 2 | [12 月 21 日第一次](https://github.com/windsup516/sdk_deploy/actions/runs/50630950862/attempts/2) | [第二次摘录](measurements-2.txt) |
| 3 | [12 月 21 日第二次](https://github.com/windsup516/sdk_deploy/actions/runs/50630950862/attempts/3) | [第三次摘录](measurements-3.txt) |

在本目录执行前两条命令即可离线复算六组结果、核对表格并运行测试。可选的后半部分通过 GitHub CLI 重新提取三次原始日志，逐份对照已保存的测量行。校验和用于发现文件损坏。公开运行链接可独立核对来源。

```bash
python3 -B series.py
python3 -B test_series.py
logs=$(mktemp -d)
for n in 1 2 3; do
    gh run view 50630950862 -R windsup516/sdk_deploy --attempt "$n" --log > "$logs/$n.log"
done
python3 -B series.py "$logs/1.log" "$logs/2.log" "$logs/3.log"
```

## 首次测量与剩余时间

2026 年 12 月 20 日在同一台原生 ARM64 运行器上交换先后顺序。两个顺序都达到[悬赏 2](https://developer.deeprobotics.cn/community/t/337)的时间比例。尚待在同一台 S10 上对比耗时、实际输入和运行表现。开发、试验和文档使用 OpenAI Codex 辅助。

| 每轮从两个新工作区开始 | 场景 | 原厂 aebe93a | 6e4fd03 | 耗时占比 | 距用时上限 |
|---|---|---:|---:|---:|---:|
| 原厂先 | 全量 | 55.543 s | 10.288 s | 18.523% | 0.820 s |
| 优化版先 | 全量 | 55.163 s | 10.300 s | 18.673% | 0.732 s |
| 原厂先 | 改参 | 36.164 s | 1.034 s | 2.858% | 2.583 s |
| 优化版先 | 改参 | 36.176 s | 1.057 s | 2.922% | 2.560 s |

按每轮未取整的秒数分别计算。全量用时上限为当轮原厂的 20%，改参为 10%。两组改参均较此前 9ac45f4 单轮的 2.474% 略慢。最新版本增加了仅重建应用时对共享依赖的检查，避免直接安装陈旧程序。完整配置、编译、链接及安装都在计时范围内。

## 复核两个包的源码范围

对照原厂 `aebe93a7` 与本次申请 `6e4fd03` 的 Git 文件记录。原有 4,463 个路径全部保留，4,449 个文件内容和模式不变，14 个文件有改动，新增 26 个文件。[逐项清单](inventory.json)列出所有改动和新增路径。开发及复核使用 OpenAI Codex 辅助。

| 未修改的部分 | 文件数 |
|---|---:|
| Eigen | 1,905 |
| 手柄第三方库 | 236 |
| ONNX Runtime | 52 |
| 策略权重 | 1 |
| S10_description | 2,207 |
| 消息及服务定义 | 20 + 1 |

从含以上两个提交的完整仓库根目录执行。脚本只读 Git 对象，逐项比较路径、文件模式和对象标识。删除原路径、改动上表目录中的文件或往这些目录内加文件都会报错。输出还要与留档逐字节对照。测试在内存中构造缺件、增件、改动和权限变化。

```bash
set -eo pipefail
d=s10-results/arm64-6e4fd03
python3 "$d/inventory.py" . | diff -u "$d/inventory.json" -
python3 -B "$d/test_inventory.py"
```

清单说明固定版本包含哪些源码。实际编译读取的输入、安装产物和运行行为需要结合下列实测记录核对。普通 SDK 包含的第三方基准程序不属于机器人应用构建目标。应用的紧凑通信适配器只覆盖默认进程间路径，具体差异见文末。

## 单独复核首次测量

在本目录用 Python 3 执行。第一条读取摘录，第二条验证能否检出 12 种人为改错。可选第三组命令从 GitHub 重新读取本次完整日志。核对程序只验证记录中的数值和选定检查项，不代替实际构建。

```bash
python3 verify.py
python3 test_verify.py
gh run view 50630950862 -R windsup516/sdk_deploy --attempt 1 --log > run.log
python3 verify.py run.log
```

## 在独立工作区复测

原生 Linux ARM64，ROS 2 Jazzy，Unix Makefiles。记录使用 GCC 13.3.0 和 CMake 3.28.3。源码根目录下的两个包保持相邻。以下命令从本仓库的完整克隆执行，自动创建全新的测试目录，参数修改仅发生在临时副本。只运行构建、产物核对和离线推理。选用已经安装好依赖的环境，保留终端输出和两个工作区的 log 目录。

```bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
base=aebe93a7db39ecfec01af40ba269b8456b733d94
trial=6e4fd03959b7d525111e8de5311919daa6e00d8e
for order in base-first trial-first; do
    dest=$(mktemp -d)
    echo "$order $dest"
    mkdir "$dest/base" "$dest/trial"
    git archive "$base" | tar -xf - -C "$dest/base"
    git archive "$trial" | tar -xf - -C "$dest/trial"
    (cd "$dest" && S10_ORDER="$order" bash trial/build-study/measure.sh) 2>&1 | tee "$dest/measure.log"
done
```

两边均由 [measure.sh](../../build-study/measure.sh) 指定四路 Make、禁用 ccache、固定 PYTHONHASHSEED=719。该种子统一生成代码中的集合顺序。没有清除内核页缓存。每次均执行同一命令。

```bash
colcon build --packages-up-to s10_sdk_deploy --cmake-args -DBUILD_PLATFORM=arm
```

仅修改每条腿第一轴的 kp 和 kd。原厂在 s10_policy_runner.hpp 中把 80 和 2 调为 81 和 2.25，改版在 s10_gains.inc 中做同样修改。保留各自的全量构建目录。原厂日志显示重新编译 main.cpp，改版日志显示重新编译 s10_gains.cpp，两边都重新链接。详细步骤见 [change.py](../../build-study/change.py)。

## 检查功能和使用边界

- 让手柄指令解析独立编译，读取当前模式时仍使用原有反馈对象。输入单元的依赖文件中已排除 Eigen。原厂、独立构建路径及拆分路径各对照 20 组按键和 2 组摇杆，均一致。未接实体手柄。
- 每轮核对 578 项 drdds 安装清单、371 份开发文件、545 份生成源码及描述、11 个库中的 907 个导出 C 函数名。双向回读 29 份 CDR 样本，解码字段一致。RobotStatus.cdr 和 nonempty-status.cdr 的原始字节存在差异。
- 四组离线推理各 224 次，同参数轨迹相同，改参后轨迹变化。每轮四个安装程序在仅回环的隔离容器内接收合成输入并依次进入待机、起立、策略、阻尼和退出。全量和改参各核对 960 个稳态输出，最大绝对误差均为 0。实测稳态增益为 80/2 与 81/2.25。
- 单独检查同秒安装，随后只选应用包构建，先还原再修改增益。两次的参数对象、链接产物和实际安装程序均与目标版本逐字节一致。两组独立 ROS 回环各 1,274 次推理，最大绝对误差 1.95 × 10⁻⁷。回环与状态机检查在计时外执行，完整步骤见[工作流](../../.github/workflows/s10-compare.yml)。
- 共享构建要求相邻的 drdds 构建目录保持可用。接口定义变更后请构建两个包。紧凑订阅适配器面向 SDK 的常规进程间传输。需要进程内通信时，在全新工作区加 `-DS10_JAZZY_WORKSPACE=OFF` 选回独立构建。详见[环境和限制](../../build-study/NATIVE.md)。
