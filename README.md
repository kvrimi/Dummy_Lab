# Dummy_Lab · Dummy 六轴机械臂

**rimi 2.6** 是面向经济款 `inverse3_v3` 主控的 Windows 桌面上位机。支持只读实时还原姿态、离线点位与轨迹预演，以及经二次确认解锁的**阶段 1 台架受控实机点动**。仓库同时提供顶层固件分级索引（严格区分本机唯一可信烧录 BIN 与逆向推导参考工程）及历次实验记录。

[快速开始](#快速开始) · [台架实机点动与装机准备](#台架实机点动与装机准备) · [模型轴向](#模型轴向) · [离线回归](#离线回归) · [主控固件](#主控固件本机固件-vs-资料固件) · [交接与待办](HANDOFF.md) · [迭代记录](ITERATION_LOG.md)

> [!IMPORTANT]
> 默认进入只读模式，启动时不会自动连接串口。操控模式默认离线模拟；经用户手动二次确认后可解锁**阶段 1 台架受控实机模式**：界面自动精简为纯 `− / +` 实时点动（步长 `1° / 2° / 5°`、默认 `10%` 低速、硬上限 `20%`），长按采用零队列积压微步续发（松手即停）、`150 ms / 600 ms` 持续双速回读追踪，急停直发 `!DISABLE`，自动拦截零位移与 `J6` 混轴；实机 `MoveL`、`!CALIBRATION` 与多点连跑保持锁定。软件回执不能替代物理断电开关。

| 只读模式 · 查看姿态 | 操控模式 · 离线预演 / 台架实机点动 |
| :---: | :---: |
| [![rimi 2.6 只读界面](studio/HGLStudio-Qt/docs/readonly-2.6.png)](studio/HGLStudio-Qt/docs/readonly-2.6.png) | [![rimi 2.6 离线操控界面](studio/HGLStudio-Qt/docs/control-2.6.png)](studio/HGLStudio-Qt/docs/control-2.6.png) |
| 查看关节角、末端位姿和曲线，导出采样。未连接、监视中和断开后均锁定编辑。 | 离线模拟 MoveJ / MoveL、编排 A–H 点位与调参；解锁 `COM4` 后自动切为纯 `− / +` 实时低速点动与 3D 同步追踪。 |

## 快速开始

**唯一启动入口为 `studio\HGLStudio-Qt\dist\2.6\rimi\rimi.exe`**。有 Windows x64 运行包时，直接双击其中的 `rimi.exe`，保留同目录的 `_internal` 文件夹。无需连接机械臂或烧录固件。

### 开发者构建运行包

Git 只同步源码。首次构建需要 Windows x64、Python 3.12 和 MinGW-w64 g++。在仓库根目录打开 PowerShell，先检查工具版本。

```powershell
python --version
g++ --version
```

确认 `python` 指向 3.12.x 后，首次运行以下命令。如果默认版本不同，请把创建环境的那一行换成 `& '你的 Python 3.12 安装目录\python.exe' -m venv .venv`。

```powershell
Set-Location .\studio\HGLStudio-Qt
python -m venv .venv
.\.venv\Scripts\python.exe -E -s -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -E -s -m pip check
.\.venv\Scripts\python.exe -E -s build.py
```

更新源码后，关闭已打开的 rimi，在 `studio/HGLStudio-Qt/` 执行 `.\.venv\Scripts\python.exe -E -s build.py`，即可更新原位置的 EXE。构建脚本使用仓库内的 [STEP 网格](studio/HGLStudio-Qt/assets/step-mesh.json.gz)，不依赖旧归档。

### 第一次离线预演

1. 保持串口断开，手动切换到**操控模式**。模拟姿态独立保存，实机回读不会自动成为运动目标。
2. 在“三维姿态”页点击“使能(模拟)”。用 **MoveJ** 指定六个关节角，或用 **MoveL** 指定末端位姿。当前 MoveL 先求逆解再做关节插值，末端轨迹可能偏离直线。
3. 在“点位编排”页保存 A–H 点位，点击“模拟执行点位”。切回只读会停止模拟，并恢复此前的只读画面。

详见[双模式操作说明](studio/HGLStudio-Qt/README.md#双模式操作)和 [MoveJ / MoveL 面板核查](research_timeline/2026-12-22_rimi-2.6操控面板可读性/README.md)。

## 台架实机点动与装机准备

当前已完成**散装台架单轴受控点动验证**，即将进入**整机装配与零位核验**阶段：

- **实机点动操作**：切至 **操控模式** → 点击 **实机已锁** 并完成安全确认打开 `COM4` → 点击 **使能(实机)** → 直接用各轴 **`−` / `+`** 点按步进（`1° / 2° / 5°`）或长按低速连续转动（零队列积压，松手同步停止）。实机速度默认 `10%`（上限 `20%`），右侧自动隐藏滑块、`MoveL`、预设姿态与离线轨迹避免误触。
- **已完成散装裸电机方向核验（2026-12-25）**：正对电机出轴安装面按 `+` 时，实测 `J1 / J4 / J5 / J6` 顺时针（CW）、`J2 / J3` 逆时针（CCW），与本机 `Core-STM32F4-fw_inverse3_v3.bin` 极性规律一致。注意 `J1–J5` 装上谐波减速器（负传动比）后输出轴转向会与裸电机相反，`J6` 无减速器保持直驱方向。
- **装机与首次上电检查清单**：
  1. 装机前断电手盘各谐波减速器及 J4 关节确认顺滑无卡顿（空载 J4 轻微电流啸叫/微震通常源于无阻尼闭环自激，装上减速器后复查温升与静音度）。
  2. 装机后先不使能，用 **只读模式** 确认 6 轴回读角与机械姿态一致。
  3. 确认驱动零位与机械限位无干涉后，再用 **操控模式（5%–10% 低速、1° 步长）** 单轴逐一微幅点动验证弯折方向，确认无撞机风险前严禁自动跑多点或整机回零。

## 模型轴向

- **只读监视、断开冻结与实机操控画面**：经整机装配实测（2026-12-25），已在 [viewport.py](studio/HGLStudio-Qt/viewport.py) 底层代码中统一内置实机方向映射 `AXIS_SIGN = (1, 1, -1, 1, -1, -1)`——`J1 / J2 / J4` 保持原方向，`J3 / J5 / J6` 相对启动姿态反向绘制；实机点动下发 `− / +` 时同步按 `AXIS_SIGN` 修正 `J3 / J5 / J6` 方向，使 3D 模型与整机实物在只读和使能模式下均保持一致。
- **J3 固件上限提醒**：因 `J5 / J6` 限位对称（`±120° / ±720°`），软件层方向修正即可全范围正常操控；而 `J3` 主控固件硬上限为 `180°`（收纳初始角），当 `J3` 已停在 `180°` 时继续展开需在固件/驱动侧翻转 `J3` 极性。
- **离线模拟**：采用标准物理 DH 关节角直接绘制。

| 取消反向前 · 主控原模型 | 当前底层代码 · 实机对应方向 |
| :---: | :---: |
| ![同一组模拟回读按主控轴向绘制](research_timeline/2026-12-23_J6只读转向与EXE入口/direct.png) | ![同一组模拟回读按实机方向绘制](research_timeline/2026-12-23_J6只读转向与EXE入口/mount.png) |

两图使用同一组离线输入 `[8, −62, 176, 12, 22, 35]°`。以 J2 为例，回读从 −75° 变为 −62°，变化量为 +13°。底层代码直接按反向转动 13° 绘制模型，关节栏和 CSV 仍记录 −62°。

- **数值核对**沿用主控原角，包括末端位姿、范围判断、曲线和 CSV。离线操控和导入轨迹使用标准物理坐标系。
- **越界提示**将主控原角与软件目标范围比较，标出超出哪一侧及相差度数。“历史帧校验”展示内置样本，不能代表当前实机。详见[J6 显示与越界复核](research_timeline/2026-12-23_J6显示与关节越界复核/README.md)。
- **后续固件整改**：上位机底层方向映射仅解决显示一致；后续仍需在主控固件层统一解决极性与软限位边界。

## 离线回归

在 `studio/HGLStudio-Qt/` 执行以下六项测试。测试使用模拟串口或禁用设备访问。检查输出是否有跳过项，遇到非零退出码立即停止。

```powershell
$tests = 'test_offline.py', 'test_lab.py', 'test_review.py',
         'test_rimi.py', 'test_memory.py', 'test_dual_mode.py'
foreach ($test in $tests) {
    Write-Output $test
    .\.venv\Scripts\python.exe -E -s -X utf8 $test
    if ($LASTEXITCODE -ne 0) { throw "$test failed" }
}
```

| 验证内容 | 测试入口 |
| --- | --- |
| 正解对照、只读查询、装配轴向切换、冻结画面和 CSV | [test_offline.py](studio/HGLStudio-Qt/test_offline.py) · [test_rimi.py](studio/HGLStudio-Qt/test_rimi.py) |
| 调参、点位、诊断、超时、断线和重连 | [test_lab.py](studio/HGLStudio-Qt/test_lab.py) · [test_review.py](studio/HGLStudio-Qt/test_review.py) |
| 采样内存、双模式互斥、运动预演和实机指令锁 | [test_memory.py](studio/HGLStudio-Qt/test_memory.py) · [test_dual_mode.py](studio/HGLStudio-Qt/test_dual_mode.py) |

构建输出在 `dist\2.6\rimi\`，分发时保留整个目录。详见[构建步骤](#开发者构建运行包)。

## 主控固件（本机固件 vs 资料固件）

为避免将外部开源源码或逆向推导稿误当作原厂源码，仓库在顶层 [firmware/](firmware/) 明确区分两类固件资料：

- **本机固件（唯一可信基准 · 无官方源码）**：详见 [firmware/01_本机固件_唯一可信BIN/](firmware/01_本机固件_唯一可信BIN/)。唯一可信官方资料为小宅资料包中的经济款烧录二进制 `Core-STM32F4-fw_inverse3_v3.bin`（`337,816` 字节，SHA-256 `488e3282...cb0f8db`），**官方未提供任何 C/C++ 源码**。
- **资料固件（参考与逆向推导 · 非原厂源码）**：详见 [firmware/02_资料固件_参考与逆向推导/](firmware/02_资料固件_参考与逆向推导/)。其中 [studio/HGLStudio-Qt/firmware/inverse3-v3/](studio/HGLStudio-Qt/firmware/inverse3-v3/) 是以开源 `switchpi/dummy (auk)` 为底本逆向拼合推导出的机器码等价重建工程（含默认复现目标与 [P0 离线验证脚本](studio/HGLStudio-Qt/firmware/inverse3-v3/p0/check.ps1)，详见[调试记录](research_timeline/2026-12-22_固件P0离线验证/README.md)），仅供机器码核对与离线模拟，**两种构建产物均不得直接当原厂固件烧录**。

> [!WARNING]
> 原版固件的 `STOP` 入口未直接广播电机失能。主控位置缓存也无法证明六轴均在线或已失能。完成实机核验前，禁止下发未经验证的运动、使能、回零或写参数指令。四项 P0 风险及其依据见[审计报告第 5 节](research_timeline/2026-12-22_Rimi-2.4审计与2.5验证/Rimi-2.4-Audit/检查报告.md)。

### 通信与几何参数

- 只读监视仅允许 `#GETJPOS` 和 `#GETLPOS`。前者读取关节缓存，后者根据关节角计算末端位姿。两者一致无法证明实物位置准确。
- 串口使用 `COM4`、`115200 8N1`，关闭 DTR 和 RTS。USB 标识为 `VID 1209 / PID 0D32 / MI_00`。
- 几何参数单位为 mm，`L_BASE=134`、`D_BASE=35`、`L_ARM=146`、`L_FOREARM=117`、`D_ELBOW=52`、`L_WRIST=62.5`。

<details>
<summary>六轴配置与启动参考角</summary>

| 关节 / CAN 节点 | 固件反馈取反 | 减速参数 | 软件角度范围 | 启动参考角 |
| --- | :---: | ---: | ---: | ---: |
| J1 / 1 | 否 | 50 | −170° 至 170° | 0° |
| J2 / 2 | 是 | 50 | −75° 至 90° | −75° |
| J3 / 3 | 否 | 50 | 35° 至 180° | 180° |
| J4 / 4 | 是 | 50 | −180° 至 180° | 0° |
| J5 / 5 | 是 | 50 | −120° 至 120° | 0° |
| J6 / 6 | 否 | 1 | −720° 至 720° | 0° |

表中取反位用于主控反馈换算，与上位机的“装配轴向”开关分开处理。历史实机静止读数 J2 为 −75°，V2 / `auk` 参考源码为 −73°。参见[上位机模型参数](studio/HGLStudio-Qt/economic.py)和[主控关节配置](studio/HGLStudio-Qt/firmware/inverse3-v3/firmware/Robot/instances/dummy_robot.cpp)。

</details>

<details>
<summary>离线重建参考固件并比对 BIN</summary>

准备 Arm GNU Toolchain 12.3.Rel1、CMake 3.31.6 和 Ninja 1.13.2，加入 PATH。在仓库根目录另开 PowerShell。

```powershell
Set-Location .\studio\HGLStudio-Qt\firmware\inverse3-v3
cmake -S firmware -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 8
Get-FileHash .\build\Core-STM32F4-fw.bin -Algorithm SHA256
```

预期 SHA-256 为 `488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db`。参考 BIN 未入库。已有该文件时，可按[固件构建说明](studio/HGLStudio-Qt/firmware/inverse3-v3/README.md)使用 `verify.py` 逐字节比较。另见[校验记录](studio/HGLStudio-Qt/firmware/inverse3-v3/校验记录.txt)和[与 auk 的差异](studio/HGLStudio-Qt/firmware/inverse3-v3/核心差异.diff)。

</details>

## 代码与研发记录

| 想了解的内容 | 入口 |
| --- | --- |
| 桌面界面、三维关节层级、渲染 | [main.py](studio/HGLStudio-Qt/main.py) · [viewport.py](studio/HGLStudio-Qt/viewport.py) · [raster.cpp](studio/HGLStudio-Qt/raster.cpp) |
| 通信控制、采样诊断、离线规划 | [monitor.py](studio/HGLStudio-Qt/monitor.py) · [bench_tx.py](studio/HGLStudio-Qt/bench_tx.py) · [telemetry.py](studio/HGLStudio-Qt/telemetry.py) · [control_sim.py](studio/HGLStudio-Qt/control_sim.py) |
| 历史实验和审计 | [研发时间线](research_timeline/) · [COM4 采样](research_timeline/2026-12-17_COM4实机调试/) · [J1 台架研究](research_timeline/2026-12-17_J1单轴测试与恢复/) · [2.4 审计与 2.5 验证](research_timeline/2026-12-22_Rimi-2.4审计与2.5验证/) |
| 主控反馈与限位 | [J6 转向和 EXE 验证](research_timeline/2026-12-23_J6只读转向与EXE入口/README.md) · [主控角小数与零位分析](research_timeline/2026-12-23_主控角小数与零位分析/README.md) · [历史越界复核](research_timeline/2026-12-23_J6显示与关节越界复核/README.md) |
| 主线变更 | [PR #1 · 只读限制](https://github.com/kvrimi/Dummy_Lab/pull/1) · [PR #2 · 装配轴向](https://github.com/kvrimi/Dummy_Lab/pull/2) · [PR #3 · 上手指南](https://github.com/kvrimi/Dummy_Lab/pull/3) · [PR #4 · J6 显示与固件离线验证](https://github.com/kvrimi/Dummy_Lab/pull/4) |

协作前先同步 `main`，阅读 [AGENTS.md](AGENTS.md)、[HANDOFF.md](HANDOFF.md) 和 [ITERATION_LOG.md](ITERATION_LOG.md)。从主线创建 `feat/<作者>-<主题>` 或 `fix/<作者>-<主题>` 分支。实验记录放入 `research_timeline/YYYY-MM-DD_主题/`，提交后更新交接单和时间线。历史版本见 [Git 标签](https://github.com/kvrimi/Dummy_Lab/tags)。

上位机参考 [Dummy-Robot](https://github.com/peng-zhihui/Dummy-Robot) 的运动学设计，主控重建参考 `switchpi/dummy` 的 `auk` 分支。参见[桌面端依赖许可](studio/HGLStudio-Qt/licenses/)与[固件许可证](studio/HGLStudio-Qt/firmware/inverse3-v3/LICENSE)。
