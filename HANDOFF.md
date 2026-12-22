# 双 Agent 协同交接单（HANDOFF.md）

> **用途**：Antigravity 与 GPT Codex 共用本文件作为上下文交接与任务看板。
> **规则**：任意一方开始工作前先读取本文件；完成一个独立任务并 `git commit` 后，更新本文件状态。

---

## 1. 当前项目主线状态

- **主线上位机**：`studio/HGLStudio-Qt/` 的 `rimi 2.6` 双模式已合入 `main`（`3c1c692`）。当前修复分支 `fix/codex-readonly-mode` 包含独立环境、面板对比度及只读模式修复。默认只读，COM4 只允许 `#GETJPOS` 和 `#GETLPOS`。操控模式与串口监视互斥，仅离线模拟，界面急停不能停止实机。
- **环境与验证**：`fix/codex-rimi26-local-env`（`373bb58`）已在本机用 Python 3.12.10 建立独立 `studio/HGLStudio-Qt/.venv`。`pip check`、六项离线回归（含 `test_dual_mode.py`，无跳过）和 `build.cmd` 均通过。源码版与运行包的六张离屏预览逐一比对一致。未连接实机。
- **历史依据**：[2.4 审计与 2.5 验证](research_timeline/2026-12-22_Rimi-2.4审计与2.5验证/)保留固件审计、BIN 校验与界面比对记录。旧资料目录只读，启动、测试和打包均不依赖它。
- **已确认的硬件/运动学基准**：
  - 串口：`COM4`、`115200 8N1`、DTR/RTS 关闭。
  - 小宅 `inverse3_v3` / `RTX_30v2` 几何常量（mm）：`L_BASE=134`, `D_BASE=35`, `L_ARM=146`, `L_FOREARM=117`, `D_ELBOW=52`, `L_WRIST=62.5`。
  - **注意**：实机静止姿态 J2 读数为 `-75°`（与 V2 参考源码 `REST_POSE` 的 `-73°` 不同），未实机核验前禁止直接向实机下发未经验证的运动/写参数指令。

---

## 2. 协同分工约定

| 角色 | 擅长任务 | 提交前缀规范 |
|---|---|---|
| **Antigravity** | 全局架构规划、跨模块研究、文档/时间线维护、代码审计与独立验证（Audit / Verification） | `[Antigravity] ...` |
| **GPT Codex** | 边界清晰的单模块开发、脚本编写、单元测试生成、局部 Bug 修复 | `[Codex] ...` |

### 工作流约定
1. **禁止再在根目录打 `.zip` 备份或复制 `v2.1` / `v2.2` 平行文件夹**，统一通过 Git 分支（`feat/...`、`fix/...`）与 Tag 管理版本。
2. 新的实验数据、串口抓包、反编译分析统一放入 `research_timeline/YYYY-MM-DD_主题/`，并附带 `README.md` 说明结论。
3. 每次完成任务后：
   - 更新 [ITERATION_LOG.md](ITERATION_LOG.md) 追加一条时间线记录。
   - 更新本文件的 **“3. 当前待办与交接指令”**。

---

## 3. 当前待办与交接指令

- [x] **主线代码与历史记录归档**：已将 `HGLStudio-Qt` 迁入 `studio/HGLStudio-Qt/`（排除 `build/`、`dist/`、`__pycache__/`、`*.log`），并将 2026-09-20 至 2026-12-22 的研究/调试/审计记录按时间顺序整理至 `research_timeline/`。
- [x] **双模式上位机架构（离线安全模拟，已合并 `main`）**：已在 `studio/HGLStudio-Qt/` 实现 `rimi 2.6`「只读模式 / 操控模式」双模式切换、安全控制栏（使能/失能/急停/解急停）、`MoveJ` / `MoveL`（DLS 逆解）模拟执行、指令预览、A–H 点位模拟执行与一键启动脚本 `run.cmd`；实机 TX 保持硬锁，6 项离线回归测试全绿。
- [x] **开发环境独立与文档同步**：`run.cmd`、`build.cmd` 只使用上位机目录的 `.venv`，已验证环境缺失时会提示并退出。新工作副本按 [README.md](README.md) 准备环境、网格与渲染库。本机可双击 `studio/HGLStudio-Qt/run.cmd` 启动。打包输出为 `dist\2.6\rimi\`，生成文件不入库。
- [x] **界面可读性**：`fix/codex-control-contrast`（`d2e7834`）包含上次独立环境维护的两次提交。MoveJ / MoveL 改用独立浅色背景，解决小窗口裁切。已核查三种尺寸的 Qt 离屏截图，六项离线回归全部通过。双模式测试增加文字对比度与控件尺寸检查。详见[前后截图和验证结果](research_timeline/2026-12-22_rimi-2.6操控面板可读性/README.md)。
- [x] **只读模式限制**：`594a228` 已锁定关节角、点位、轨迹和 DCE / PID 编辑。未连接时显示示意姿态，断开后保留冻结读数。离线编辑须手动切到操控模式，实机回读不会自动成为模拟目标。六项离线回归已通过，见[操作说明与截图](studio/HGLStudio-Qt/README.md#双模式操作)。
- [ ] **实机操控前置条件**：在独立固件分支修复 [检查报告.md](research_timeline/2026-12-22_Rimi-2.4审计与2.5验证/Rimi-2.4-Audit/检查报告.md) 第 5 节的 4 个 P0 阻断项并完成台架实测核验。保持实机控制指令锁定。
