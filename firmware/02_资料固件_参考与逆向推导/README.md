# 02 · 资料固件（外部参考与逆向推导 · 非本机官方源码）

本清单列出的所有固件代码与二进制文件均属于**参考资料固件或逆向推导工程**，**不是本机官方源码**。后续对话仅在需要做“机器码对照”或“未来自研固件设计参考”时按需查阅，**严禁直接当作本机现状依据**。

## 一、仓库内保留的参考/逆向推导工程

1. **[../../studio/HGLStudio-Qt/firmware/inverse3-v3/](../../studio/HGLStudio-Qt/firmware/inverse3-v3/)**
   - **性质**：**逆向等价重建推导稿（非官方源码）**。以公开开源 `switchpi/dummy`（`auk` 分支）为底本修改参数与链接顺序，使编译出的 BIN 与经济款烧录 BIN（`488e3282...cb0f8db`）逐字节一致，并附带 `p0/` 离线锁定模拟测试。
   - **限制**：变量名、注释、源码组织均非原厂源码；保留原路径仅为兼容离线校验脚本 `p0/check.ps1` 与历史文档链接。
2. **[../../research_timeline/2026-12-21_Dummy-auk分析与汉化/Dummy-auk-CN/](../../research_timeline/2026-12-21_Dummy-auk分析与汉化/Dummy-auk-CN/)**
   - **性质**：外部开源 `switchpi/dummy (auk)` 核心文件的中文注释学习稿（其 J2 参考角 `-73°`、减速比 `30/24/50` 与本机经济款不同）。
3. **[../../research_timeline/2026-12-20_rimi固件研究/](../../research_timeline/2026-12-20_rimi固件研究/)**
   - **性质**：早期固件正运动学与反馈结构学习笔记。

## 二、本地只读归档目录中的外部资料固件（默认禁止 AI 读取）

位于 `../Dummy_Archive_只读资料/00_固件分类总览/02_资料固件（外部参考与逆向推导_非本机源码）/` 及 `../Dummy_Archive_只读资料/Dummy资料/`：

- `Core-STM32F4-fw_RTX_30v2.bin`（另一款 `RTX_30v2` 主控二进制，J6 减速比与方向位不同，**非本机经济款**）
- `Ctrl-Step-STM32-fw2.bin`（资料包附带驱动板二进制，未核实是否与本机 6 块驱动板实际烧录一致）
- `Dummy资料/1.Dummy V2任同学整理/2.Firmware/`（开源 V2 资料固件，**非本机**）
- `Dummy资料/Dummy-Robot-main/Dummy-Robot-main/2.Firmware/`（稚晖君原版开源资料固件，**非本机**）
