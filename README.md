# swarm-like-xqc

用 Codex 原生多 Agent 调度本地 Qwen4，让云端 Astra 负责规划与验收，本地模型负责实现和自检。项目在一台 8 GiB 显存的 Windows 笔记本上，用同一个 Blender 动画任务对照了三种分工方式。

**这次结果是 C 组比纯云端协作节省 39.7% 的 API 等价费用，但耗时达到它的 2.46 倍。** 单 Agent 在这次首轮对照中费用最低，原生云端协作最快。本地模型能接手部分工作，单卡排队和长时间推理抵消了部分收益。

[观看或下载 C 组成片](results/C/engine.mp4) · [可编辑 Blender 工程](results/C/engine.blend) · [逐轮数据](results/usage.csv) · [Worker 明细](results/workers.csv) · [工程与媒体校验](results/metadata.json)

![C 组最终成片的八个画面，依次展示车队、吊装、冠环合拢、反应堆、喷口、冰裂与集群点火](results/C/final-contact.jpg)

## 实验设计

[任务书](experiment/brief.md)要求制作一部 12 秒的原创硬科幻短片，在冰封星球上建造并启动九座行星发动机。任务涵盖机械结构、工业城区、车队、地下能源、冰川与云层，以及从吊装到点火的动画。交付目标为自包含的 Blender 工程、建模源码和 1920 × 1080、24 fps 的无声动画。

| 组别 | 首轮策略 | 交付源码 |
| --- | --- | --- |
| A · Codex | 关闭子 Agent，主模型独立完成 | [A 首轮提交](results/A/) |
| B · Codex Swarm | Astra 自主选择子模型和分工。实际使用 6.3 Astra、6.2 Astra 和 6.2 Sol | [B 首轮提交](results/B/) |
| C · Codex + Qwen4 | Astra 通过 Codex 原生子线程委派，本地 Strata 在同一块 GPU 上串行推理 | [C 复核定稿](results/C/) |

三组主模型均为 `gpt-6.3-astra`，推理强度为 `high`。初始工作区、任务、八帧写实参考图和首轮 3,600 秒预算相同。每组使用独立的 Codex 会话和目录，先读[离线 API 速查](experiment/API.md)，仅编写源码并静态检查。全部提交后才进入 Blender 验证。模型工作期间禁止启动 Blender，C 组同时监测 WSL 和 Docker。调度由 Astra 自主决定，没有固定委派比例。

本仓库保留 2026 年 12 月的最终有效实验。A、B 使用封存的首轮记录，C 使用 128K 配置重测。**只有 C 组完成了视觉复核和正式渲染**，因此下表只比较三组首轮，不给三组画质排名。每组只有一次有效首轮，不能据此推断其他任务的平均表现。

## 首轮结果

| 组别 | 用时 | 子线程 | 6.3 Astra Token | 全部云端 Token | Qwen4 Token | API 等价费用 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 26 分 30 秒 | 0 | 3,009,856 | 3,009,856 | 0 | $4.002 |
| B | 23 分 57 秒 | 3 | 6,006,954 | 7,964,768 | 0 | $8.622 |
| C | 58 分 55 秒 | 7 | 6,189,431 | 6,189,431 | 1,478,979 | $5.201 |

相对 A，C 首轮费用高 30.0%，耗时为 A 的 2.22 倍。B 的云端总量还包括 Astra 选用的其他型号。C 的 Qwen4 Token 单列。时间包含工具执行、子线程等待和调度，独立启动服务、离线验证和渲染另计。

费用按[项目冻结价表](experiment/pricing.py)估算，基于实验时的 [OpenAI API 价格页](https://developers.openai.com/api/docs/pricing)，按响应区分未缓存输入、缓存读取、缓存写入和输出。推理已含在输出中。等价费用不代表订阅账单，本地推理的电费、硬件成本未计入。

## C 组实际发生了什么

| 阶段 | 用时 | Astra 输入 | Astra 输出 | Qwen4 输入 | Qwen4 输出 | API 等价费用 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 首轮实现 | 58 分 55 秒 | 6,154,411 | 35,020 | 1,367,239 | 111,740 | $5.201 |
| 视觉复核与修订 | 14 分 58 秒 | 2,968,859 | 12,812 | 583,350 | 15,058 | $2.766 |
| 有效合计 | 1 小时 13 分 53 秒 | 9,123,270 | 47,832 | 1,950,589 | 126,798 | $7.967 |

- **交付分工**　Qwen4 完成共享几何与材质库、发动机主体初稿和独立集成检查。冰川、车队和部分返工未在限时内交付，Astra 接手补齐。视觉复核时，本地任务没有及时提交补丁，最终由 Astra 调整构图、尾焰、立面、冰川和云层。
- **实际用量**　有效两轮共 14 个本地子线程。Astra 共 9,171,102 Token，输入缓存命中约 96.5%。Qwen4 完成响应共 2,077,387 Token，其中输出的 102,568 Token 用于推理，占 80.9%。含推理时本地输出占两模型输出的 72.6%，双方都扣除推理后为 36.4%。这两个比例都不能代表最终代码贡献。
- **等待与速度**　129 次本地请求中 116 次完成，13 次连接中断。完成响应与引擎记录匹配后，加权解码速度为 64.2 Token/s。单次最长服务前间隔约 687 秒，包含排队、客户端处理与重试。多个线程的等待会重叠。一次连接中断前引擎还生成了 27,591 Token，未计入完成响应。
- **上下文**　完成请求中最大输入 63,662、最大输出 43,300、单请求输入输出合计峰值 63,817，分别取各项最大值。没有记录到因上下文或输出上限造成的截断。128K 解决了这次任务的容量问题，单 GPU 上的长推理仍会拖延其他 Worker。
- **异常与计时**　一次复核因监测到短暂的 WSL 进程而作废，从同一份首轮提交重新执行。有效两轮隔离检查通过。计入作废尝试后，模型与工具共耗时 1 小时 19 分 35 秒，API 等价费用约 $8.89。正式渲染在第 123 帧后遇到系统重启，核验工程和已有帧后从第 124 帧续渲。首轮开始至成片验证共 2 小时 46 分 05 秒，含中断与恢复。

最终工程包含 431 个物体、214 个网格、51 种材质和 6 个镜头标记。288 帧连续，H.264 成片已完整解码。终场能辨认九座发动机，云雾降低了远景对比度，冰裂在全景中不够突出。公开版工程已清除本机用户目录记录，重新打开后的场景检查与原工程一致。

下一轮最值得验证的是让 Worker 先交付能单独检查的小补丁，减少同一时刻等待 GPU 的任务，并在长时间没有文件变化时让 Astra 重新分配。现有数据不足以证明进一步扩大窗口会降低费用。

## 实现边界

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

## 运行

### 1. 只检查发布结果

安装 [uv](https://docs.astral.sh/uv/) 和 Git，在 Windows PowerShell 中执行。下列测试无需模型、云端登录、参考图或 Blender。

```powershell
git clone https://github.com/Astonomy/swarm-like-xqc.git
Set-Location swarm-like-xqc
uv sync --locked
uv run --locked --offline python -m unittest -v test_native_swarm test_film_pipeline
uv run --locked --offline python verify_results.py
```

可直接打开 `results/C/engine.blend`，或播放 `results/C/engine.mp4`。三组的 `engine.py` 需要在 Blender 的 Python 环境运行。只做静态检查时无需执行场景。

### 2. 部署本地模型并使用原生子线程

实测环境为 Windows x64、Python 3.12、RTX 4060 Laptop 8 GiB、32 GiB 系统内存、支持 CUDA 13 的 NVIDIA 驱动。需要 `curl.exe`、足够的模型与临时分片空间，以及可使用目标模型的 Codex 账号。CLI 与引擎安装器均校验固定 SHA-256。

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
# 复现实验范围，三组独立首轮，仅对 C 组做视觉复核与正式渲染
uv run --locked --offline python experiment/batch_pipeline.py --finish-c-only

# 或者在另一个干净克隆中，对三组全部复核并制作并排成片
uv run --locked --offline python experiment/batch_pipeline.py
```

`uv --offline` 只控制依赖解析，云端 Codex 仍需联网。运行产物在 `experiment/batch-native/`，包含提交清单、用量、审核记录和媒体。已有提交会按哈希复用。断点续渲使用 `--render-only`。请勿将原始 CLI 日志、认证文件和模型缓存提交到仓库。

## 上游来源与致谢

| 组件 | 上游与本项目用法 |
| --- | --- |
| Qwen4-35B-A3B | [Qwen 官方 Hugging Face 模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)。本实验使用 [ISTA-DASLab 发布的 GSQ-RCO GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) 中的 Q3_K 与 Q8_0 n-gram 表。[下载器](download.py)记录文件名、字节数与校验值。 |
| Strata | [Niko1221/Strata v0.2.34](https://github.com/Niko1221/Strata/releases/tag/v0.2.34) 的 Windows CUDA 13 发行包与 [Qwen4 部署说明](https://github.com/Niko1221/Strata/blob/v0.2.34/docs/QWEN4_35B.md)。[本机启动脚本](strata_local.py)负责下载、准备权重与设置缓存。 |
| Codex 原生协作 | 使用 [OpenAI Codex CLI 0.179.0](https://github.com/openai/codex/tree/rust-v0.179.0) 和 [Subagents 文档](https://developers.openai.com/codex/subagents/)。线程生命周期与工具由官方 [MultiAgent v2](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/core/src/tools/handlers/multi_agents_v2.rs) 和 [spawn 实现](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/core/src/tools/handlers/multi_agents_v2/spawn.rs) 提供。[安装脚本](install_codex.py)从官方 npm 包获取 CLI。 |
| 画面与验证 | [Blender 5.3 Python API](https://docs.blender.org/api/5.3/)、[FFmpeg 与 ffprobe](https://ffmpeg.org/documentation.html)。场景由各组脚本生成，参考帧未用作场景贴图。 |

这是独立的集成与评测项目。模型、推理引擎、Codex CLI、第三方源码和开发者本机配置均不随仓库分发。上游组件适用各自许可。
