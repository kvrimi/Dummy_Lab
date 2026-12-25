# GitHub Copilot Instructions (`Dummy_Lab`)

请严格遵循仓库根目录的 `AGENTS.md`、`HANDOFF.md`、`ITERATION_LOG.md` 与 `README.md` 中的约定：

- **项目结构与固件分级**：主线上位机位于 `studio/HGLStudio-Qt/`（`PySide6` + `raster.cpp`）；固件分级索引位于顶层 `firmware/`（`01_本机固件_唯一可信BIN` vs `02_资料固件_参考与逆向推导`）；历史实验、抓包、审计与验证归档于 `research_timeline/YYYY-MM-DD_主题/`。
- **固件读取红线（严禁跨版本混读）**：本机唯一可信固件资料是小宅经济款烧录二进制 `Core-STM32F4-fw_inverse3_v3.bin`（SHA-256 `488e3282...cb0f8db`，**官方无源码**）。`studio/HGLStudio-Qt/firmware/inverse3-v3/` 仅为基于开源 `auk` 的逆向等价推导参考稿；默认**禁止**去本地归档翻读 `V2`、`PRO`、`RTX_30v2`、`Dummy-Robot-main` 等外部资料固件来推断本机参数。
- **硬件安全边界（阶段 1 台架解锁）**：`COM4`、`115200 8N1`、关闭 `DTR/RTS`。默认只读与离线模拟；仅在用户显式二次确认后允许进入台架受控实机模式（`!START`、`!DISABLE`、限速 ≤20% 的 7 参数单步 `&MoveJ` 与 `#GETJPOS` 同步；急停直发 `!DISABLE`，拦截零位移与 `J6` 混轴，继续锁定实机 `MoveL` 与多点连跑）。所有自动化测试必须使用模拟串口，禁止触碰真实设备。
- **版本与提交**：开工前 `git pull`；新任务建议使用 `feat/<作者>-<主题>` 或 `fix/<作者>-<主题>` 分支；提交前缀使用 `[Copilot] ...`（多人协作可写 `[<姓名>/Copilot] ...`）；不要创建 `.zip` 备份或平行版本文件夹，也不要强制提交 `.gitignore` 忽略的文件（`.exe`、`.dll`、`.npz`、`.zip`、`build/`、`dist/`）。
- **rimi 2.6**：只读监视与操控模式互斥；操控模式支持离线模拟及经手动确认解锁的阶段 1 台架受控实机单步 `MoveJ`。已移除 `.cmd` 启动/构建脚本，使用 `.\.venv\Scripts\python.exe -E -s build.py` 构建，日常仅启动 `dist\2.6\rimi\rimi.exe`。
- **收尾同步**：完成独立任务后，同步更新 `ITERATION_LOG.md` 与 `HANDOFF.md`。按 `AGENTS.md` 使用 `studio/HGLStudio-Qt/.venv` 运行六项离线回归（`test_offline.py`、`test_lab.py`、`test_review.py`、`test_rimi.py`、`test_memory.py`、`test_dual_mode.py`）。
