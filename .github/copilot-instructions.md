# GitHub Copilot Instructions (`Dummy_Lab`)

请严格遵循仓库根目录的 `AGENTS.md`、`HANDOFF.md`、`ITERATION_LOG.md` 与 `README.md` 中的约定：

- **项目结构与固件分级**：主线上位机位于 `studio/HGLStudio-Qt/`（`PySide6` + `raster.cpp`）；固件分级索引位于顶层 `firmware/`（`01_本机固件_唯一可信BIN` vs `02_资料固件_参考与逆向推导`）；历史实验、抓包、审计与验证归档于 `research_timeline/YYYY-MM-DD_主题/`。
- **固件读取红线（严禁跨版本混读）**：本机唯一可信固件资料是小宅经济款烧录二进制 `Core-STM32F4-fw_inverse3_v3.bin`（SHA-256 `488e3282...cb0f8db`，**官方无源码**）。`studio/HGLStudio-Qt/firmware/inverse3-v3/` 仅为基于开源 `auk` 的逆向等价推导参考稿；默认**禁止**去本地归档翻读 `V2`、`PRO`、`RTX_30v2`、`Dummy-Robot-main` 等外部资料固件来推断本机参数。
- **硬件安全红线**：`COM4`、`115200 8N1`、关闭 `DTR/RTS`。实机静止 J2 读数为 `-75°`（与 V2 / `auk` 参考源码 `-73°` 不同），且固件 `STOP` 未直接广播电机失能。未完成实机核验前，禁止生成或执行向实机下发未经验证运动/使能/写参数指令的代码，保持只读与离线模拟验证；不要在上位机额外翻转 J3 / J5 符号。
- **版本与提交**：开工前 `git pull`；新任务建议使用 `feat/<作者>-<主题>` 或 `fix/<作者>-<主题>` 分支；提交前缀使用 `[Copilot] ...`（多人协作可写 `[<姓名>/Copilot] ...`）；不要创建 `.zip` 备份或平行版本文件夹，也不要强制提交 `.gitignore` 忽略的文件（`.exe`、`.dll`、`.npz`、`.zip`、`build/`、`dist/`）。
- **rimi 2.6**：只读监视与操控模式互斥，操控模式仅离线模拟。保留实机控制指令锁定，模拟急停无法停止实机。已移除 `.cmd` 启动/构建脚本，使用 `.\.venv\Scripts\python.exe -E -s build.py` 构建，日常仅启动 `dist\2.6\rimi\rimi.exe`。
- **收尾同步**：完成独立任务后，同步更新 `ITERATION_LOG.md` 与 `HANDOFF.md`。按 `AGENTS.md` 使用 `studio/HGLStudio-Qt/.venv` 运行六项离线回归（`test_offline.py`、`test_lab.py`、`test_review.py`、`test_rimi.py`、`test_memory.py`、`test_dual_mode.py`）。
