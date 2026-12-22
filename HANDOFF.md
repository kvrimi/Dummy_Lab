# 双 Agent 协同交接单（HANDOFF.md）

> **用途**：Antigravity 与 GPT Codex 共用本文件作为上下文交接与任务看板。
> **规则**：任意一方开始工作前先读取本文件；完成一个独立任务并 `git commit` 后，更新本文件状态。

---

## 1. 当前项目主线状态

- **最新上位机代码**：已迁入本仓库 `studio/HGLStudio-Qt/`（对应 `rimi 2.4` + `2.5` 验证阶段；`../Dummy_Archive_只读资料/GPT Dummy data/` 保留为只读历史归档）。
- **最新验证进展**：`research_timeline/2026-12-22_Rimi-2.4审计与2.5验证/Rimi-2.5-Verification/`（BIN 校验、回归测试与 UI 截图比对）与 `Rimi-2.4-Audit/`。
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
- [ ] **下一步（Antigravity / GPT Codex）**：
  - 后续如需开放实机操控，必须先在独立固件分支修复 [检查报告.md](research_timeline/2026-12-22_Rimi-2.4审计与2.5验证/Rimi-2.4-Audit/检查报告.md) 第 5 节的 4 个 P0 阻断项并完成台架实测核验。
  - 若需运行上位机或测试，双击 `studio/HGLStudio-Qt/run.cmd` 或按 `README.md` 配置 `.venv`；注意 `.gitignore` 已忽略 `*.dll` 与 `*.npz`（本地已保留 `raster.dll` 与 `robot.npz`；如缺失可运行 `prepare.py` / 重新编译 `raster.cpp`）。
