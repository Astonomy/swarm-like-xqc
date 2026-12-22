# swarm-like-xqc

![TL;DR · 同一项 Blender 任务，C 组相对 B 组的 API 等价费用低 39.7%，首轮耗时为 2.46 倍](assets/tldr.svg)

**TL;DR · 用本地 Qwen4 替换 Codex 的云端子 Agent，能省钱吗？** 在这次 12 秒科幻短片任务中，首轮 API 等价费用从 8.62 美元降到 5.20 美元，省了 **3.42 美元**，但多等了 **约 35 分钟**。三组中，单 Agent 最省钱，原生 Codex Swarm 最快。

[使用方法](#使用方法) · [逐轮数据](results/usage.csv) · [Worker 明细](results/workers.csv) · [任务书](experiment/brief.md) · [上游来源](#上游来源与致谢)

## 实验结果

| 分组 | 首轮用时 | 子 Agent | 6.3 Astra Token | 云端总 Token | 本地 Qwen4 Token | API 等价费用 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** · Codex 单 Agent | 26:30 | 0 | 3,009,856 | 3,009,856 | 0 | **$4.002** |
| **B** · Codex Swarm | **23:57** | 3 | 6,006,954 | 7,964,768 | 0 | $8.622 |
| **C** · Codex + Qwen4 | 58:55 | 7 | 6,189,431 | 6,189,431 | 1,478,979 | $5.201 |

**实测机器**　机械革命翼龙 15 Pro · Ryzen 7 8845H（8 核 16 线程） · RTX 4060 Laptop（8 GiB） · 32 GiB DDR5-5600

<details>
<summary>查看系统、驱动、推理与渲染配置</summary>

| 项目 | 本次配置 |
| --- | --- |
| 主机与存储 | MECHREVO Yilong15Pro Series GM5HG0A · 2 × 16 GiB 内存 · YMTC PC411 1 TB NVMe SSD |
| 操作系统 | Windows Server 2025 Standard Evaluation x64 · 24H2 · 26100.33158 |
| NVIDIA | GeForce RTX 4060 Laptop GPU · 驱动 617.42 · nvidia-smi 报告 CUDA UMD 13.4 |
| 运行环境 | Python 3.12.12 · uv 0.11.7 · Codex CLI 0.179.0 |
| 云端主模型 | 三组均为 `gpt-6.3-astra` · `high` · 首轮限时 60 分钟 |
| C 组本地推理 | Strata 0.2.34 · Qwen4-35B-A3B Q3_K · 131,072 Token 窗口 · INT8 KV · 显存驻留 20,480 Token · MTP 3 · 预填充批量 2,048 · 单并发 |
| 三组渲染 | Blender 5.3.0 · Cycles OptiX · 自适应采样上限 16 · OpenImageDenoise · FFmpeg H.264 |

</details>

### 三组成片 · 同一个冰封星球，三种拍法

| A · 界潮 | B · 子午线 | C · Frostline |
| :---: | :---: | :---: |
| [![A 组完整动画预览](assets/A.webp)](results/A/engine.mp4) | [![B 组完整动画预览](assets/B.webp)](results/B/engine.mp4) | [![C 组完整动画预览](assets/C.webp)](results/C/engine.mp4) |
| [↓ 1080p 原片](https://github.com/Astonomy/swarm-like-xqc/raw/refs/heads/main/results/A/engine.mp4) · [源码](results/A/) | [↓ 1080p 原片](https://github.com/Astonomy/swarm-like-xqc/raw/refs/heads/main/results/B/engine.mp4) · [源码](results/B/) | [↓ 1080p 原片](https://github.com/Astonomy/swarm-like-xqc/raw/refs/heads/main/results/C/engine.mp4) · [源码](results/C/) · [工程](results/C/engine.blend) |

三列均为 12 秒循环预览。原片为 **1920 × 1080 · 24 fps · 288 帧**，由 Blender 5.3 Cycles OptiX 渲染。A、B 直接使用首轮封存源码，C 使用一次视觉复核后的定稿。**表格只计首轮，C 的复核与三组的渲染均未计入。** 每组一次有效首轮，画质留给读者比较。

<details>
<summary><strong>实验条件与费用口径</strong></summary>

三组独立完成[冰封星球行星推进工程](experiment/brief.md)。从工程车队、冠环吊装、地下送能，到喷口展开、冰层开裂和集群点火，模型自主设计分镜、几何、材质、灯光和动画。

- **共同条件**　主模型均为 `gpt-6.3-astra`，推理强度为 `high`，工作区、八帧风格参考、任务书和 3,600 秒首轮预算相同。各组在独立目录串行执行，先读[离线 API 速查](experiment/API.md)。模型只编写源码并静态检查。所有首轮完成后才启动 Blender。
- **分工**　A 关闭委派。B 由 Astra 自选线程和模型，实际使用 6.3 Astra、6.2 Astra 和 6.2 Sol。C 由 Astra 设计接口与验收条件，原生子线程调用 Strata 上的 Qwen4-35B-A3B Q3_K，单 GPU 串行推理。主模型自主调度，没有固定委派比例。
- **数据**　A、B 采用封存的首轮记录，C 使用 128K 窗口重测。首轮时间包括工具与等待，格式为分、秒。Astra Token 已包含在云端总数内。相对 A，C 首轮费用高 30.0%，耗时为 A 的 2.22 倍。
- **费用**　采用[实验冻结价表](experiment/pricing.py)，参照 [OpenAI API 价格页](https://developers.openai.com/api/docs/pricing)，分别计入未缓存输入、缓存读取、缓存写入和输出。推理已计入输出。估算不代表订阅账单，未计本地电费与硬件折旧。

</details>

<details>
<summary><strong>C 组复盘 · 为什么 7 个本地 Worker 没有更快？</strong></summary>

| 阶段 | 用时 | Astra 输入 | Astra 输出 | Qwen4 输入 | Qwen4 输出 | API 等价费用 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 首轮实现 | 58 分 55 秒 | 6,154,411 | 35,020 | 1,367,239 | 111,740 | $5.201 |
| 视觉复核与修订 | 14 分 58 秒 | 2,968,859 | 12,812 | 583,350 | 15,058 | $2.766 |
| 有效合计 | 1 小时 13 分 53 秒 | 9,123,270 | 47,832 | 1,950,589 | 126,798 | $7.967 |

- **交付分工**　Qwen4 完成共享几何与材质库、发动机主体初稿和独立集成检查。冰川、车队和部分返工未在限时内交付，Astra 接手补齐。视觉复核时，本地任务没有及时提交补丁，最终由 Astra 调整构图、尾焰、立面、冰川和云层。
- **实际用量**　有效两轮共 14 个本地子线程。Astra 共 9,171,102 Token，输入缓存命中约 96.5%。Qwen4 完成响应共 2,077,387 Token，其中输出的 102,568 Token 用于推理，占 80.9%。含推理时本地输出占两模型输出的 72.6%，双方都扣除推理后为 36.4%。这两个比例都不能代表最终代码贡献。
- **等待与速度**　129 次本地请求中 116 次完成，13 次连接中断。完成响应与引擎记录匹配后，加权解码速度为 64.2 Token/s。单次最长服务前间隔约 687 秒，包含排队、客户端处理与重试。多个线程的等待会重叠。一次连接中断前引擎还生成了 27,591 Token，未计入完成响应。
- **上下文**　完成请求中最大输入 63,662、最大输出 43,300、单请求输入输出合计峰值 63,817，分别取各项最大值。没有记录到因上下文或输出上限造成的截断。128K 解决了这次任务的容量问题，单 GPU 上的长推理仍会拖延其他 Worker。
- **异常与计时**　一次复核因监测到短暂的 WSL 进程而作废，从同一份首轮提交重新执行。有效两轮隔离检查通过。计入作废尝试后，模型与工具共耗时 1 小时 19 分 35 秒，API 等价费用约 $8.89。C 组正式渲染在第 123 帧后遇到系统重启，核验工程和已有帧后从第 124 帧续渲。首轮开始至成片验证共 2 小时 46 分 05 秒，含中断与恢复。

C 组最终工程包含 431 个物体、214 个网格、51 种材质和 6 个镜头标记。288 帧连续，H.264 成片已完整解码。终场能辨认九座发动机，云雾降低了远景对比度，冰裂在全景中不够突出。公开版工程已清除本机用户目录记录，重新打开后的场景检查与原工程一致。

下一轮最值得验证的是让 Worker 先交付能单独检查的小补丁，减少同一时刻等待 GPU 的任务，并在长时间没有文件变化时让 Astra 重新分配。现有数据不足以证明进一步扩大窗口会降低费用。

</details>

<details>
<summary><strong>实现原理 · Codex 原生子线程如何接入 Strata</strong></summary>

```mermaid
flowchart TD
    A[Astra 设计分镜、接口和验收条件] --> B[Codex 原生 spawn_agent]
    B --> C[Qwen4 读取独立任务书并实现模块]
    C --> D{静态检查}
    D -- 失败 --> C
    D -- 通过 --> E[Astra 集成与验收]
    E --> F[提交源码并卸载本地模型]
    F --> G[Blender 构建、重开、抽帧]
    G --> H{需要返工且有余量}
    H -- 是 --> I[退出 Blender 后复核]
    I --> A
    H -- 否且验证通过 --> J[渲染与视频校验]
```

[启动器](native_swarm.py)为单次 Codex 会话生成模型目录，在随机回环端口提供 Responses 路由。Astra 请求转到 Codex 云端，模型名为 `qwen4` 的请求只发往本地 Strata，并重新生成本地鉴权头。其他型号被该混合路由拒绝。B 组直接使用原生 Codex。

C 组用 `model="qwen4"`、`reasoning_effort="low"` 和 `fork_turns="none"` 建立子线程。为避免重复转发历史和图像，主模型先写入 `qwen_tasks/<task_name>.md`，Worker 依据任务名读取任务书并写入自己的文件。[策略提示](experiment/strategy.py)引导分工，[静态检查器](experiment/check_modules.py)和[评测控制器](experiment/batch_pipeline.py)负责检查、封存、资源隔离与渲染。失败时最多追加两轮，每轮 900 秒。Astra 可在跨模块阻塞或临近截止时直接修复。

</details>

## 使用方法

### 1. 只检查发布结果

安装 [uv](https://docs.astral.sh/uv/) 和 Git，在 Windows PowerShell 中执行。下列测试无需模型、云端登录、参考图或 Blender。

```powershell
git clone https://github.com/Astonomy/swarm-like-xqc.git
Set-Location swarm-like-xqc
uv sync --locked
uv run --locked --offline python -m unittest -v test_native_swarm test_film_pipeline
uv run --locked --offline python verify_results.py
```

三组原片都在 `results/<组别>/engine.mp4`。可用 Blender 5.3 打开 [C 组可编辑工程](results/C/engine.blend)。三组的 `engine.py` 需要在 Blender 的 Python 环境运行。只做静态检查时无需执行场景。

### 2. 部署本地模型并使用原生子线程

以下命令适用于 Windows x64 和支持 CUDA 13 的 NVIDIA 驱动。需要 `curl.exe`、足够的模型与临时分片空间，以及可使用目标模型的 Codex 账号。CLI 与引擎安装器均校验固定 SHA-256。

```powershell
uv run --locked install_codex.py
$codex = ".\experiment\cli\package\vendor\x86_64-pc-windows-msvc\bin\codex.exe"
& $codex login
& $codex
```

首次登录后让官方 CLI 刷新模型目录，再退出 CLI。确认账号模型目录包含 `gpt-6.3-astra`。已登录且缓存可用时可跳过登录。模型或服务权限因账号而异，项目不会替换不可用的主模型。

```powershell
# 默认从 Hugging Face 下载。连接困难时先执行下一行
# $env:HF_ENDPOINT = "https://hf-mirror.com"
uv run --locked strata_local.py install
uv run --locked --offline strata_local.py start
uv run --locked --offline strata_local.py status
uv run --locked --offline python native_swarm.py
```

默认 Q3_K 权重，INT8 KV，`--max-context 131072`、`--kv-resident 20480`、预填充批量 2048、MTP 3、并发 1。20,480 表示显存驻留窗口，其余 KV 由系统内存承载。Codex 的自动压缩阈值为 98,304，约留出 32K 给生成、工具结果和分词差异。转发器默认 `QWEN4_MAX_OUTPUT_TOKENS=0`，客户端显式限制和实际剩余窗口仍有效。可在重启服务前设置 `QWEN4_CONTEXT_TOKENS`。

独立启动的服务在空闲后卸载模型。结束后可用 `uv run --locked --offline strata_local.py stop` 退出。启动器也可以自行启动和停止模型。运行前关闭 WSL、Docker Desktop 和 Blender，只在可信工作区使用。云端主模型能看见任务、参考图和相关工具结果。本地 Worker 可以使用 Codex 沙箱允许的工具。勿在任务书中写入密钥。

### 3. 重跑 Blender 实验

使用干净克隆，确保已安装 Blender 5.3、FFmpeg 和 ffprobe，并配置好上述 CLI 和 Strata。设置 `BLENDER_EXE` 指向可执行文件，默认位置为 `D:\Blender\blender.exe`。任务将调用付费或消耗订阅配额的云端模型，并运行模型生成的场景脚本，请先确认运行环境适合执行这些脚本。

原始参考视频和抽帧图没有再分发。请使用有权使用的素材生成 `experiment/style-reference.jpg`。若使用不同的参考图，结果只能作为新实验。原实验参考图与任务哈希见 [metadata.json](results/metadata.json)。

```powershell
ffmpeg -v error -i "行星发动机+太空电梯.mp4" -vf "fps=1,select='eq(n,4)+eq(n,11)+eq(n,17)+eq(n,27)+eq(n,34)+eq(n,59)+eq(n,80)+eq(n,150)',scale=680:306,tile=2x4:padding=4:color=0x192229" -frames:v 1 -q:v 2 experiment/style-reference.jpg
```

在另一 PowerShell 窗口运行 `.\experiment\observe_batch.ps1` 记录短时进程。然后任选一种模式运行。

```powershell
# 三组各跑一次首轮，随后只对 C 组执行复核与渲染。如需从封存源码直接渲染，见下方第 4 步
uv run --locked --offline python experiment/batch_pipeline.py --finish-c-only

# 若需要三组都经过复核，在另一个干净克隆中改用以下命令
uv run --locked --offline python experiment/batch_pipeline.py
```

`uv --offline` 只控制依赖解析，云端 Codex 仍需联网。运行产物在 `experiment/batch-native/`，包含提交清单、用量、审核记录和媒体。已有提交会按哈希复用。断点续渲使用 `--render-only`。请勿将原始 CLI 日志、认证文件和模型缓存提交到仓库。

### 4. 从已发布的 A、B 源码重新渲染

只需本地 Blender、FFmpeg、ffprobe 与第 1 步安装的依赖，无需调用模型。先关闭 Strata 引擎和其他 Blender 进程，再从仓库根目录执行。每组使用独立的输出副本，正式渲染会持续占用 GPU。

```powershell
$env:BLENDER_EXE = "D:\Blender\blender.exe"
foreach ($arm in "A", "B") {
    $dest = ".runtime/replay/$arm"
    if (Test-Path $dest) { throw "Output folder already exists: $dest" }
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    Copy-Item "results/$arm/*.py", "results/$arm/interfaces.json" -Destination $dest
    uv run --locked --offline python -c "import sys; from pathlib import Path; sys.path.insert(0,'experiment'); import film_media as m; p=Path(sys.argv[1]); sys.exit(0 if m.build(p) and m.preview(p) and m.render(p) else 1)" $dest
    if ($LASTEXITCODE) { throw "Render failed: $arm" }
}
```

场景脚本会由 Blender 执行。每组输出目录包含 `engine.blend`、预览和 `engine.mp4`。发布版的文件哈希与视频参数见 [metadata.json](results/metadata.json)。

## 上游来源与致谢

| 组件 | 上游与本项目用法 |
| --- | --- |
| Qwen4-35B-A3B | [Qwen 官方 Hugging Face 模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)。本实验使用 [ISTA-DASLab 发布的 GSQ-RCO GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) 中的 Q3_K 与 Q8_0 n-gram 表。[下载器](download.py)记录文件名、字节数与校验值。 |
| Strata | [Niko1221/Strata v0.2.34](https://github.com/Niko1221/Strata/releases/tag/v0.2.34) 的 Windows CUDA 13 发行包与 [Qwen4 部署说明](https://github.com/Niko1221/Strata/blob/v0.2.34/docs/QWEN4_35B.md)。[本机启动脚本](strata_local.py)负责下载、准备权重与设置缓存。 |
| Codex 原生协作 | 使用 [OpenAI Codex CLI 0.179.0](https://github.com/openai/codex/tree/rust-v0.179.0) 和 [Subagents 文档](https://developers.openai.com/codex/subagents/)。线程生命周期与工具由官方 [MultiAgent v2](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/core/src/tools/handlers/multi_agents_v2.rs) 和 [spawn 实现](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/core/src/tools/handlers/multi_agents_v2/spawn.rs) 提供。[安装脚本](install_codex.py)从官方 npm 包获取 CLI。 |
| 画面与验证 | [Blender 5.3 Python API](https://docs.blender.org/api/5.3/)、[FFmpeg 与 ffprobe](https://ffmpeg.org/documentation.html)。场景由各组脚本生成，参考帧未用作场景贴图。 |

这是独立的集成与评测项目。模型、推理引擎、Codex CLI、第三方源码和开发者本机配置均不随仓库分发。上游组件适用各自许可。
