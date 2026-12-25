# AGENTS.md

本仓库（`Dummy_Lab`）是 **Dummy 六轴机械臂（小宅经济款主控）** 的统一研发仓库，包含原生桌面端上位机 `studio/HGLStudio-Qt/`（`rimi 2.6`）、顶层固件分级索引 `firmware/`（区分**本机唯一可信烧录 BIN**与**外部参考/逆向推导资料固件**）以及按时间线归档的研发与验证记录 `research_timeline/`。

## 1. 开始任务前必读

1. `README.md`：项目全貌、目录结构、运行与构建测试命令。
2. `firmware/README.md`：**本机固件 vs 资料固件分级说明（必读，防止跨版本混读源码）**。
3. `HANDOFF.md`：当前主线状态、分工约定与待办事项。
4. `ITERATION_LOG.md`：全部研发演进时间线。

## 2. 固件资料分级与读取禁令（防止乱读其他文件）

- **本机固件（唯一可信基准，无官方源码）**：本机唯一可信的官方固件资料是小宅资料包中的**经济款烧录二进制 `Core-STM32F4-fw_inverse3_v3.bin`**（`337,816` 字节，SHA-256 `488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db`，清单见 `firmware/01_本机固件_唯一可信BIN/`，本地实体文件归档于 `../Dummy_Archive_只读资料/00_固件分类总览/01_本机固件（唯一可信烧录BIN_无官方源码）/`）。**官方没有提供任何 C/C++ 源码。**
- **资料固件（参考与逆向推导，非本机原厂源码）**：仓库内的 `studio/HGLStudio-Qt/firmware/inverse3-v3/`（基于开源 `auk` 逆向等价重建的推导工程，保留原路径供 `p0/check.ps1` 离线校验）、`research_timeline/` 中的 `Dummy-auk-CN`，以及本地归档 `02_资料固件` 中的 `RTX_30v2.bin`、`V2 任同学版`、`Dummy-Robot-main`、`PRO` 等**统统属于参考资料固件**（详见 `firmware/02_资料固件_参考与逆向推导/`）。
- **AI 读取红线**：在后续任何对话中，**默认禁止**去本地归档目录翻读 `V2`、`PRO`、`RTX_30v2`、`Dummy-Robot-main` 等外部资料固件来推断本机行为；引用 `inverse3-v3/` 重建工程时必须明确它是“逆向推导参考稿”而非官方源码，本机行为一律以经济款烧录 BIN 机器码与实机实测为准。

## 3. 硬件基准与安全红线（必须严格遵守）

- **双模式与阶段 1 台架解锁边界**：默认启动为只读模式（仅允许 `#GETJPOS` / `#GETLPOS`）。无论是否连接，关节、点位、轨迹编辑与 DCE / PID 调参只允许在操控模式下进行。操控模式启动默认仍为离线模拟；经用户手动二次确认（散装/台架已固定电机、无机械干涉、手边可断电）后，允许连接 `COM4` 进入**阶段 1 台架受控实机模式**（仅开放 `!START`、`!DISABLE`、低速上限 `20%` 的 7 参数单步 `&MoveJ` 与 `#GETJPOS` 读回；强制拦截零位移与 `J6` 混轴联动，急停按钮直发 `!DISABLE`，继续锁定实机 `MoveL`、`!CALIBRATION` 与多点自动连跑）。
- **串口参数**：`COM4`、`115200 8N1`、关闭 `DTR` / `RTS`；USB 标识 `VID 1209 / PID 0D32 / MI_00`。
- **几何常量（mm）**：`L_BASE=134`、`D_BASE=35`、`L_ARM=146`、`L_FOREARM=117`、`D_ELBOW=52`、`L_WRIST=62.5`。
- **六轴风险提示**：实机静止姿态 J2 读数为 `-75°`（与 V2 / `auk` 参考源码 `-73°` 不同）；且原厂经济款固件 `STOP` 入口未直接广播电机失能（因此实机急停必须直发 `!DISABLE`）。
- **整机安全边界**：完成整机装配、方向与零位核验前，**禁止**整机带载自动跑轨迹或直接下发未经确认的回零/校准/写参数指令；自动化回归测试必须始终使用模拟串口，禁止打开真实设备。
- **不要二次翻转 J3 / J5**：主控已完成方向符号与初值换算，上位机直接采用回读角。

## 4. Git 与协作规范

- 开工前先执行 `git pull` 拉取最新 `main`。
- 多人或新功能开发请从 `main` 新建分支：`feat/<作者>-<主题>` 或 `fix/<作者>-<主题>`，避免直接覆盖 `main`。
- 提交信息使用清晰前缀：
  - Antigravity：`[Antigravity] ...`
  - GPT Codex：`[Codex] ...`（同学的 Codex 可用 `[<姓名>/Codex] ...`）
  - GitHub Copilot：`[Copilot] ...`（同学可用 `[<姓名>/Copilot] ...`）
- **禁止**在根目录打 `.zip` 备份或复制 `v2.1` / `v2.2` 平行文件夹；**禁止**强制提交 `.gitignore` 忽略的大型压缩包、`.exe`、`.dll`、`.npz` 或构建目录（`build/`、`dist/`、`__pycache__/`）。
- 新增实验、抓包或审计记录统一放在 `research_timeline/YYYY-MM-DD_主题/` 下。
- 完成独立任务并提交后：
  1. 在 `ITERATION_LOG.md` 下方追加一条记录。
  2. 更新 `HANDOFF.md` 的待办与交接指令。

## 5. 常用验证命令

先按 [README.md](README.md) 在 `studio/HGLStudio-Qt/` 下用 Python 3.12 建立独立 `.venv` 并准备本地资源。开发、打包和测试均使用该环境，不依赖历史归档。在此目录下执行六项离线回归，使用模拟串口或禁用设备访问。

```powershell
.\.venv\Scripts\python.exe -E -s test_offline.py
.\.venv\Scripts\python.exe -E -s test_lab.py
.\.venv\Scripts\python.exe -E -s test_review.py
.\.venv\Scripts\python.exe -E -s test_rimi.py
.\.venv\Scripts\python.exe -E -s test_memory.py
.\.venv\Scripts\python.exe -E -s test_dual_mode.py
```

在上位机目录执行 `.\.venv\Scripts\python.exe -E -s build.py` 构建运行包，缺少 `robot.npz` 时自动从 `assets/step-mesh.json.gz` 生成。日常只启动 `dist\2.6\rimi\rimi.exe`，保留配套的 `_internal` 目录。更新上位机后重新打包并验证 EXE。
