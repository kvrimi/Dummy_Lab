# AGENTS.md

本仓库（`Dummy_Lab`）是 **Dummy 六轴机械臂（经济款 `inverse3_v3` 主控）** 的统一研发仓库，包含原生桌面端上位机 `studio/HGLStudio-Qt/`（`rimi 2.6`）、可复现构建并带中文注释的主控固件 `studio/HGLStudio-Qt/firmware/inverse3-v3/` 以及按时间线归档的研发与验证记录 `research_timeline/`。

## 1. 开始任务前必读

1. `README.md`：项目全貌、目录结构、运行与构建测试命令。
2. `HANDOFF.md`：当前主线状态、分工约定与待办事项。
3. `ITERATION_LOG.md`：截至 `2026-12-22` 的全部研发演进时间线。

## 2. 硬件基准与安全红线（必须严格遵守）

- **双模式边界**：默认只读模式只允许 `#GETJPOS` / `#GETLPOS`。无论是否连接，关节、点位、轨迹编辑与 DCE / PID 调参只允许在操控模式下进行。操控模式仅限离线模拟，与只读监视互斥。保留实机控制指令锁定，界面急停仅作用于模拟器。
- **串口参数**：`COM4`、`115200 8N1`、关闭 `DTR` / `RTS`；USB 标识 `VID 1209 / PID 0D32 / MI_00`。
- **几何常量（mm）**：`L_BASE=134`、`D_BASE=35`、`L_ARM=146`、`L_FOREARM=117`、`D_ELBOW=52`、`L_WRIST=62.5`。
- **六轴风险提示**：实机静止姿态 J2 读数为 `-75°`（与 V2 / `auk` 参考源码 `-73°` 不同）；且固件 `STOP` 入口未直接广播电机失能。
- **硬性禁令**：在完成实机核验前，**禁止**向实机下发未经验证的运动、使能、回零或写参数指令；修改上位机与通信逻辑时优先保持只读并在离线模拟模式下验证。
- **不要二次翻转 J3 / J5**：主控已完成方向符号与初值换算，上位机直接采用回读角。

## 3. Git 与协作规范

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

## 4. 常用验证命令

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
