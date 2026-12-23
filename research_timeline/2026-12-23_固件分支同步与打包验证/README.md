# 固件分支同步与 rimi 2.6 打包验证

`49588c4` 将 `main` 的 `3edc1fe` 合入 `fix/codex-firmware-p0`。合并前固件分支为 `168669f`。仅根目录三份 Markdown 文件产生冲突，已保留两侧记录。上位机与主线一致，`studio/HGLStudio-Qt/firmware/` 相对合并前无差异。

## 验证结果

- 仓库内 Python 3.12 环境的 `pip check` 通过。[六项离线回归](../../README.md#离线回归)全部通过，无跳过。501 组正解对照最大位置差为 2.24 × 10⁻¹³ mm，仅验证模型。
- [P0 验证脚本](../../studio/HGLStudio-Qt/firmware/inverse3-v3/p0/check.ps1)通过原版缺陷复现、10,000 组模拟轨迹、反馈及停止故障测试和锁定版 ARM ELF 验证。链接器仍提示 LOAD 段具备 RWX 权限。未烧录，未连接实机。
- 核对 `run.cmd` 的工作目录和启动命令，使用同一 `.venv\Scripts\pythonw.exe -E -s main.py` 入口附加 `--preview`，与 `rimi.exe --preview` 离屏比对。`preview`、`bare`、`comparison`、`points`、`lab`、`diagnostics` 六张 PNG 逐字节相同。
- 另从新 EXE 的 PyInstaller 归档加载应用模块，在本地虚拟环境运行 `test_offline.py`、`test_rimi.py`、`test_dual_mode.py`。三项均通过，包含模拟串口回读、[六轴装配方向](../2026-12-22_rimi只读装配轴向/)、开关切换、冻结姿态、CSV 和实机指令锁检查。确认 `MOUNT_AXIS = (1, -1, -1, 1, -1, -1)`，`REAL_TX_LOCKED = True`。

## 本机运行包

旧版源码窗口占用了 `raster.dll`，未关闭该窗口。按 [build.cmd](../../studio/HGLStudio-Qt/build.cmd) 的编译与打包参数，将同一份 `raster.cpp` 单独编译到 `build/merge-3edc1fe/raster.dll`，由 PyInstaller 收入运行包。常规重建时先关闭旧窗口，再运行 `build.cmd`。

运行包位于 `studio/HGLStudio-Qt/dist/2.6/rimi/`，保留整个目录。此次 `rimi.exe` 大小为 4,607,420 字节，SHA-256 为 `1af01b35dbe46de77a08b2a453d8fed3d91db92670a87cf3bc987181056461ec`。构建产物未纳入 Git。
