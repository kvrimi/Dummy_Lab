# 双 Agent 协同交接单（HANDOFF.md）

> **用途**：Antigravity 与 GPT Codex 共用本文件作为上下文交接与任务看板。
> **规则**：任意一方开始工作前先读取本文件；完成一个独立任务并 `git commit` 后，更新本文件状态。

---

## 1. 当前项目主线状态

- **最新上位机代码**：位于 `../GPT Dummy data/HGLStudio-Qt`（对应 `rimi 2.4` + `2.5` 验证阶段，尚未迁入本协同仓库）。
- **最新验证进展**：`../GPT Dummy data/Rimi-2.5-Verification`（BIN 校验、回归测试与 UI 截图比对）。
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

- [ ] **待决策（用户确认后执行）**：是否将 `../GPT Dummy data/HGLStudio-Qt` 作为主线代码正式迁入本仓库 `studio/` 目录，并统一用 Git 管理后续 2.5+ 迭代。
- [ ] **下一步给 GPT Codex 的提示**：先阅读本仓库根目录的 `README.md`、`ITERATION_LOG.md` 和 `HANDOFF.md`，遵循新的目录与 Git 提交规范，不再在 `GPT Dummy data` 根目录生成新的 `.zip` 备份。
