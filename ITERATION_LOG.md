# Dummy 机械臂项目历史迭代时间线（Iteration Log）

> 本文档按时间正序记录研究、固件分析、实机调试与上位机迭代。
> 第一节记录迁移前的历史版本，路径相对原资料目录，状态为当时进度。统一仓库的迭代见第二节，当前主线与交接事项见 [HANDOFF.md](HANDOFF.md)。

---

## 一、历史演进总览（2026-12-17 ~ 2026-12-22）

| 日期 | 阶段 / 项目 | 核心动作与结论 | 关键产物位置（相对 `../GPT Dummy data`） | 状态 |
|---|---|---|---|---|
| **2026-12-17 20:20~20:55** | COM4 首次实机调试 | 建立 `dummy_serial_mcp.ps1` + `check_pose.py`；测得 `COM4`（115200 8N1）；完成六轴逐台断电转轴与单接 J1 测试，发现 J2 静止显示 `-75°` 与 V2 源码 `-73°` 不符 | `Dummy_COM4调试记录.md`、`COM4_20261217_*.csv`、`compare_encoders.py` | 实验数据 |
| **2026-12-17 21:00~21:32** | J1 单轴离线测试与恢复研究 | J1 离线台架测试与恢复逻辑分析 | `J1_Bench/`、`J1_Recovery/` | 专项研究 |
| **2026-12-18** | 小宅上位机与主控 BIN 静态分析 | 反编译 `DummyTOOL20260102.exe`；分析 `Core-STM32F4-fw_RTX_30v2.bin` 与 `inverse3_v3.bin`；推导标准 DH 参数（134, 35, 146, 117, 52, 62.5 mm）并离线正运动学交叉验证（103 组通过） | `Xiaozhai_analysis/README.md`、`fk_offline.cpp`、`test_fk.py`、`小宅电机资料/` | 重要基准 |
| **2026-12-19 10:59~12:02** | HGLStudio 1.0 / 1.1-STEP | 初代上位机原型与 STEP 装配体网格提取 | `HGLStudio/`、`HGLStudio_STEP/`、`HGLStudio-1.1-STEP/` | 历史版本 |
| **2026-12-19 11:42~12:23** | HGLStudio-Qt 2.0 ~ 2.1 + Audit | 转向原生 PySide6/Qt Widgets 桌面版；完成 2.0、2.1 构建与 `HGL-Audit` 审计 | `HGLQt/`、`HGLStudio-Qt/`、`HGL-Audit/` | 历史版本 |
| **2026-12-19 19:50~20:15** | HGLStudio-Qt 2.2 → rimi 2.3 → rimi 2.4 | 品牌切换为 `rimi`；加入点位编排、离线 DCE/PID 调参、曲线诊断、只读 COM4 监视与 2.4 内存优化 | `HGLStudio-Qt/`（`README.md` 为 `rimi 2.4`）、`rimi-2.3/2.4-*.zip` | 历史版本 |
| **2026-12-20 16:07~16:12** | rimi 固件专项研究 | 固件结构与装配体核对 | `rimi-firmware-study/`（`README.md`、`assembly.md`、`reference.md`） | 专项研究 |
| **2026-12-21 ~ 12-22 10:50** | Dummy-auk 源码分析与汉化 | 整理 `auk-core-sources.json`，完成 `Dummy-auk` 及中文注释版 `Dummy-auk-CN` | `Dummy-auk/`、`Dummy-auk-CN/先看这里.md` | 参考基准 |
| **2026-12-22 11:10~11:22** | Rimi-inverse3-v3 固件研究 | `inverse3_v3` 主控源码中文注释与对比 `auk` 差异 | `Rimi-inverse3-v3/README.md` | 固件分支 |
| **2026-12-22 11:42~11:54** | Rimi 2.4 审计 & 2.5 验证 | 完成 `Rimi-2.4-Audit` 检查报告；推进 `Rimi-2.5-Verification`（`check_bin.py`、回归结果与截图比对） | `Rimi-2.4-Audit/检查报告.md`、`Rimi-2.5-Verification/`、`HGLStudio-Qt/` | 迁移前验证 |

---

## 二、统一仓库迭代记录

| 日期 | 负责 Agent | 分支 / 版本 | 迭代目标与核心结论 | 关联目录 / Commit |
|---|---|---|---|---|
| 2026-12-22 | Antigravity | `main` | 初始化双 Agent 协同仓库，梳理历史时间线并建立 `HANDOFF.md` | 初始提交 |
| 2026-12-22 | Antigravity | `main` | 迁入 `HGLStudio-Qt` 至 `studio/`，并将 2026-12-17 ~ 12-22 历史研究与审计验证记录按时间顺序归档至 `research_timeline/` | `studio/HGLStudio-Qt/`、`research_timeline/` |
| 2026-12-22 | Antigravity | `main` | 清理本地冗余构建产物；将 `legacy-hglstudio-qt` 转为归档标签 `archive/hglstudio-qt-legacy` 并移除旧分支；重写展示级 `README.md`（含上位机截图、固件重建说明、基准参数与快速开始） | `README.md`、`archive/hglstudio-qt-legacy` |
| 2026-12-22 | Antigravity | `main` | 新增 `AGENTS.md` 与 `.github/copilot-instructions.md`，让 Codex / Copilot 等 Agent 自动加载项目规范与安全红线 | `AGENTS.md`、`.github/copilot-instructions.md` |
| 2026-12-22 | Antigravity | `feat/dual-mode` → `main` | 上位机升级为「只读模式 / 操控模式（离线模拟）」双模式架构（`rimi 2.6`）：新增 `control_sim.py` 安全模拟器（含 DLS 逆解、电机侧减速比规划修复 P0 25 倍速/NaN 风险、使能目标对齐、急停锁存与实机 TX 硬锁）；主界面增加双模式切换、安全控制栏、MoveJ/MoveL 操控子页、指令预览、A–H 点位模拟执行与一键启动脚本 `run.cmd`；6 项离线回归测试全部通过并已合入 `main` | `studio/HGLStudio-Qt/control_sim.py`、`main.py`、`style.qss`、`workspace_pages.py`、`test_dual_mode.py`、`run.cmd` |
| 2026-12-22 | GPT Codex | `fix/codex-rimi26-local-env` · rimi 2.6 | 在上位机目录创建 Python 3.12.10 独立 `.venv`，移除启动和打包时的解释器回退，更新 2.6 文档、截图与构建目录。`pip check`、六项离线回归和打包通过，源码版与运行包六张离屏预览逐张一致。未连接实机。 | `373bb58` · `studio/HGLStudio-Qt/`、`README.md`、`AGENTS.md`、`.github/copilot-instructions.md` |
| 2026-12-22 | GPT Codex | `fix/codex-control-contrast` · rimi 2.6 | 修复 MoveJ / MoveL 深底深字和 1060 × 700 窗口裁切。双模式测试在 100%、125%、150% 缩放下通过，六项离线回归均通过。重新打包后核对样式表及六张预览，均与源码版一致。未连接实机。 | `d2e7834` · [面板显示核查](research_timeline/2026-12-22_rimi-2.6操控面板可读性/README.md) |
| 2026-12-22 | GPT Codex | `fix/codex-readonly-mode` · rimi 2.6 | 未连接、监视中、断开后三种只读状态均锁定关节、点位、轨迹和调参编辑。切换模式时隔离姿态并停止模拟回放。六项离线回归无跳过，模拟串口、鼠标键盘切换及三档缩放检查通过。未连接实机。 | `594a228` · [只读界面](studio/HGLStudio-Qt/docs/readonly-2.6.png) |
| 2026-12-22 | GPT Codex | `fix/codex-readonly-mode` → `main` | 合并 rimi 2.6 独立环境、MoveJ / MoveL 面板可读性与只读模式修复，同步交接单。合并前复跑 `pip check` 和六项离线回归，全部通过，无跳过。实机控制仍锁定。 | [PR #1](https://github.com/kvrimi/Dummy_Lab/pull/1) · `373bb58`、`d2e7834`、`594a228` |
| 2026-12-22 | GPT Codex | `fix/codex-firmware-p0` · inverse3_v3 | 模拟原版 BIN 复现 4 个 P0。加入六轴新鲜度检查、首次目标对齐、独立停止锁存、同步规划和错误清理。10,000 组离线规划、锁定版 ARM ELF 模拟及上位机六项回归通过。未连接或烧录实机，驱动和台架验证待完成。 | `9ee39f0` · [调试步骤和结果](research_timeline/2026-12-22_固件P0离线验证/README.md) |
| 2026-12-22 | GPT Codex | `fix/codex-rimi-axis-display` · rimi 2.6 | 只读监视和冻结模型默认按现场反馈修正 J2、J3、J5、J6 的相对转向，可切回主控轴向。保留原始角度、位姿核对、CSV 和离线操控。六项离线回归、三档缩放检查及打包通过。未连接实机，J6 实际减速比和装配零位待核实。 | `3e65a16` · [原因分析与离线对照](research_timeline/2026-12-22_rimi只读装配轴向/) |
| 2026-12-23 | GPT Codex | `fix/codex-readme-rimi26` · rimi 2.6 | [PR #2](https://github.com/kvrimi/Dummy_Lab/pull/2) 合入后重写项目首页，补充双模式操作、同一帧的四轴显示对照、离线回归和固件复现说明。仓库内链接、图片路径、`pip check` 和六项离线回归均通过，未连接实机。 | `91427a9` · [项目首页](README.md) · [交接单](HANDOFF.md) |
| 2026-12-23 | GPT Codex | `main` → `fix/codex-firmware-p0` | 合入四轴显示修复及最新文档，保留 P0 固件。六项离线回归、P0 模拟验证通过。重新打包 rimi 2.6，复测 EXE 内模块，六张预览与源码版逐字节一致。未连接实机。 | `49588c4` · [同步与打包验证](research_timeline/2026-12-23_固件分支同步与打包验证/README.md) |
| 2026-12-23 | GPT Codex | `fix/codex-j6-display-limits` → `fix/codex-firmware-p0` | J6 恢复按主控原角显示，保留 J2、J3、J5 的装配反向。提示原角偏离软件目标范围的度数。复核 540 帧旧记录，当前现场仍待取证。六项离线回归、打包、六张预览比对和包内模块复测通过，未连接实机。 | `2871a27`、`8df48c1` · [J6 与越界复核](research_timeline/2026-12-23_J6显示与关节越界复核/README.md) |
| 2026-12-23 | GPT Codex | `fix/codex-firmware-p0` · 技术报告 | 追溯反馈圈数、启动参考角和两位小数回包，复核 9 份历史 CSV 共 540 帧。区分非零静止值、末位波动与缺轴缓存。当前机械零位尚未实测。 | `55bfc0b` · [主控角小数与零位分析](research_timeline/2026-12-23_主控角小数与零位分析/README.md) |
| 2026-12-23 | GPT Codex | `fix/codex-firmware-p0` → `main` | 汇总 P0 离线验证目标、J6 只读模型修正、原角越界提示及技术报告。合并前复跑六项上位机回归、P0 验证和两份历史数据复核脚本，均通过。保留实机控制锁与台架核验待办。 | [PR #4](https://github.com/kvrimi/Dummy_Lab/pull/4) · `9ee39f0`、`2871a27`、`55bfc0b` |
| 2026-12-23 | GPT Codex / Antigravity | `fix/codex-j6-exe` → `main` | 按现场反馈将只读与冻结模型 J6 转向反转（装配反向 `J2 / J3 / J5 / J6`，保留主控原角与越界提示）；移除 `run.cmd` 与 `build.cmd`，改用 `build.py` 构建并统一唯一启动入口为 `dist\2.6\rimi\rimi.exe`；Antigravity 接手复跑 `pip check`、六项离线回归及源码/EXE 法兰视角校验通过后同步文档并合入 `main`。 | `5a8925f` · [J6 只读转向与 EXE 验证](research_timeline/2026-12-23_J6只读转向与EXE入口/README.md) |
| 2026-12-23 | Antigravity | `fix/antigravity-control-audit` → `main` | 结合减速器装机后只读四轴方向实测结论，完成上位机主动控制代码审查与修复：记录板载固件 `J2/J3/J5/J6` 极性反转硬阻断并加 `FIRMWARE_POLARITY_VERIFIED` 双重锁；修复 `sim.current_q` 与草稿预览起点脱节、急停全路径覆盖、`MoveJ` 第 7 参数速度与真实 `\n` 帧封装、`MoveL→MoveJ` 安全转换及 `solve_ik_dls` 截断复验与单步跳变保护；六项离线回归与 `rimi.exe` 重新打包验证全部通过并合入 `main`。 | [主动控制审查与修复报告](research_timeline/2026-12-23_主动控制代码审查与修复/README.md) |
| 2026-12-23 | Antigravity | `docs/firmware-classification` → `main` | 建立「本机固件 vs 资料固件」双层分级隔离：在本地归档新建 `00_固件分类总览/` 独立存放唯一可信的小宅经济款烧录 `Core-STM32F4-fw_inverse3_v3.bin`（无官方源码）；在仓库顶层新建 `firmware/`（`01_本机固件_唯一可信BIN` 与 `02_资料固件_参考与逆向推导`），并将禁止跨版本乱读资料固件写入 `AGENTS.md`、`.github/copilot-instructions.md`、`README.md` 与 `HANDOFF.md`。 | [固件分级目录](firmware/README.md) |
| 2026-12-24 | Antigravity | `fix/antigravity-unify-model-axes` → `main` | 按方案 A 移除界面“装配轴向”勾选框与顶部“装配反向”文字，在 `viewport.py` 底层代码直接固化 `AXIS_SIGN = (1, -1, -1, 1, -1, -1)` 映射只读监视与冻结帧；更新 `test_offline.py`、`test_rimi.py` 与文档，六项离线回归通过并重新打包 `dist\2.6\rimi\rimi.exe` 合入 `main`。 | `studio/HGLStudio-Qt/viewport.py`、`main.py`、`test_offline.py`、`test_rimi.py` |
| 2026-12-25 | Antigravity | `feat/antigravity-bench-control-stage1` → `main` | 按阶段 1 分级解锁方案，更新 `AGENTS.md` 安全边界并新增 `bench_tx.py` 台架受控实机通道：在操控模式增加需手动二次确认的 `实机已锁 / 断开实机` 切换，支持 `!START`、`!DISABLE`（急停直发 `!DISABLE`）、限速 ≤20% 的 7 参数单步 `&MoveJ` 与 `#GETJPOS` 回读，强制拦截零位移与 `J6` 混轴联动，继续锁定实机 `MoveL` 与多点连跑；新增模拟串口全链路测试，六项离线回归与 `rimi.exe` 重新打包验证全绿并合入 `main`。 | `studio/HGLStudio-Qt/bench_tx.py`、`main.py`、`style.qss`、`test_dual_mode.py`、`AGENTS.md` |
| 2026-12-25 | Antigravity | `feat/antigravity-realtime-jog` → `main` | 在操控模式为 J1–J6 新增实时同步点动与长按连动（`− / +` 按钮、可选步长 `1° / 2° / 5°`，长按 `180 ms` 节拍步进、松手即停并回读 `#GETJPOS`，实机默认 `10%` 低速），实机电机与 3D 模型同步跟随；六项离线回归、对比度检查及 `rimi.exe` 重新打包验证全绿并合入 `main`。 | `studio/HGLStudio-Qt/main.py`、`style.qss`、`test_dual_mode.py` |
| 2026-12-25 | Antigravity | `fix/antigravity-bench-jog-only` → `main` | 按现场散装测试反馈精简阶段 1 实机界面为纯 `− / +` 同步点动（连接实机时自动隐藏滑块、`MoveL`、预设姿态与离线轨迹卡片，数值框只读）；修复刚使能因未动轴 `≤ 1°` 边界编码器抖动导致单轴点动被静默拦截的缺陷，拦截提示同步显示在操控预览栏；六项离线回归与 `rimi.exe` 重新打包验证全绿并合入 `main`。 | `studio/HGLStudio-Qt/bench_tx.py`、`main.py`、`test_dual_mode.py` |
| 2026-12-25 | Antigravity | `fix/antigravity-bench-sync-model` → `main` | 修复实机模式 3D 模型误套用 `AXIS_SIGN` 导致 `J2` 抬臂 / `J3` 展开在画面中反向穿模撞机的缺陷（`实机待机` / `实机操控` 恢复标准物理关节角渲染）；将实机点动改为基于真实 `#GETJPOS` 回读的连续 `150 ms` 实时追踪（3D 模型不再提前跳变、长按不积压位移、松手平滑跟至停稳）；六项离线回归与 `rimi.exe` 重新打包验证全绿并合入 `main`。 | `studio/HGLStudio-Qt/viewport.py`、`main.py`、`test_dual_mode.py` |
| 2026-12-25 | Antigravity | `refactor/antigravity-bench-sync-cleanup` → `main` | 优化实机回读架构为持续双速同步（运动中 `150 ms` 追踪到位并提示 `[实机到位]`，静止自动降频为 `600 ms` 轻心跳，根治旧版 350 ms 单次回读导致切轴时才补刷上一轴的滞后问题）；串口收发前优先 `reset_input_buffer()` 清除残留字节；清理 `main.py` 实机模式下已废弃的滑块草稿/执行死分支与遗留 `rimi.spec`；六项离线回归与 `rimi.exe` 重新打包验证全绿并合入 `main`。 | `studio/HGLStudio-Qt/bench_tx.py`、`main.py`、`test_dual_mode.py` |
| 2026-12-25 | Antigravity | `fix/antigravity-jog-reply-desync` → `main` | 结合用户录屏精确定位 `[实机拦截] 回包格式不符`、长按失效与切轴慢一拍根因：`&MoveJ` 后的异步尾行 `ok\r\n` 被紧随的 `#GETJPOS` 误读导致 `jog_once` 报错中断且不启动 `jogTimer`。现改为 `_read_joints_locked` 自动跳过异步短回执行并移除 `move_j` 后同步阻塞读回，由 `150 ms` 追踪器无缝接管；六项离线回归与 `rimi.exe` 重新打包验证全绿并合入 `main`。 | `studio/HGLStudio-Qt/bench_tx.py`、`main.py`、`test_dual_mode.py` |
| 2026-12-25 | Antigravity | `fix/antigravity-jog-instant-stop` → `main` | 优化实机长按点动为零队列积压模式：长按期间每 `110 ms` 回读真实角度，仅在距离上一步目标 `≤ 0.45°` 时才续发下一 `≤ 1.0°` 微步，确保主控 FIFO 队列零积压，松手即同步停止不继续滑行；新增零积压单测，六项离线回归与 `rimi.exe` 重新打包验证全绿并合入 `main`。 | `studio/HGLStudio-Qt/main.py`、`test_dual_mode.py` |
| 2026-12-25 | Antigravity | `docs/antigravity-readme-pre-assembly` → `main` | 同步更新首页 `README.md` 与交接单 `HANDOFF.md`：补充阶段 1 纯 `− / +` 实机点动、零积压松手即停、`150 ms / 600 ms` 持续追踪、散装电机方向实测结论及整机装配前检查清单，准备进入装机阶段。 | `README.md`、`HANDOFF.md` |
| 2026-12-25 | Antigravity | `fix/antigravity-assembled-axes` → `main` | 按整机装配实测反馈（只读 J2 反向、使能 J3/J5/J6 反向），将 `viewport.py` 统一修正为 `AXIS_SIGN = (1, 1, -1, 1, -1, -1)` 并同时作用于只读与实机操控 3D 视图；`main.py` 实机点动 `− / +` 按 `AXIS_SIGN` 同步修正 `J3 / J5 / J6` 下发方向并针对 `J3` 抵达固件 `180°` 上限给出明确提示；更新 `test_rimi.py`、`test_dual_mode.py`、文档并重新打包 `rimi.exe` 合入 `main`。 | `studio/HGLStudio-Qt/viewport.py`、`main.py`、`test_rimi.py`、`test_dual_mode.py` |
