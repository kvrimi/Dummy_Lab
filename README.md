<div align="center">

# Dummy_Lab

**Dummy 六轴机械臂全栈研发仓库 · 上位机软件 · 主控固件源码 · 运动学与实机验证**

![Platform](https://img.shields.io/badge/Platform-Windows%20x64-0078D6?style=flat-square&logo=windows)
![UI](https://img.shields.io/badge/UI-PySide6%20%2F%20Qt%206.8.3-41CD52?style=flat-square&logo=qt)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Firmware](https://img.shields.io/badge/MCU-STM32F405%20%7C%20inverse3__v3-03234B?style=flat-square&logo=stmicroelectronics)
![Safety](https://img.shields.io/badge/Serial%20Mode-Read--Only%20Verified-orange?style=flat-square)

<br/>

<img src="studio/HGLStudio-Qt/docs/preview.png" alt="rimi 2.4 三维姿态工作台" width="88%" />

<sub><b>rimi 2.4（HGLStudio-Qt）</b>原生桌面端三维姿态工作台 · 支持装饰外壳 / 原始 STEP 切换、固件轴线叠加与参考姿态比对</sub>

</div>

---

## 项目简介

`Dummy_Lab` 是围绕 **Dummy 六轴机械臂（经济款 `inverse3_v3` 主控）** 的统一研发仓库，完整沉淀了从底层固件源码分析到上层桌面应用与实机调试的全部核心资产：

- 🖥️ **原生桌面端上位机（`studio/HGLStudio-Qt/` · `rimi 2.4`）**
  基于 `Python 3.12` + `PySide6 / Qt Widgets` + 自研 C++ 光栅渲染库（`raster.cpp`）打造。支持三维姿态可视化、A–H 点位编排与线性插值、离线位置 DCE / 速度 PID 调参、曲线诊断与极值包络、以及严格限定的**只读 COM4 串口监视**（`#GETJPOS` / `#GETLPOS`）。
- 🧠 **主控固件逐字节重建与中文注释（`studio/HGLStudio-Qt/firmware/inverse3-v3/`）**
  针对 STM32F405 主控 `Core-STM32F4-fw_inverse3_v3.bin`（`337,816` 字节，SHA-256 `488e3282...cb0f8db`）完成可复现构建，重建镜像与资料包参考 BIN **逐字节一致**。对 14 个核心应用、协议、运动学与控制文件（2,701 行）补写了逐行中文注释，并附带与 `auk` 分支的精简差异（`核心差异.diff`）。
- 🔬 **按时间线归档的研发与验证记录（`research_timeline/`）**
  完整收录 `2026-09-20` 至 `2026-12-22` 期间的学习计划、COM4 实机抓包 CSV、J1 单轴台架测试与恢复研究、上位机静态分析与离线 DH 验证、`Dummy-auk` 中文注释、`Rimi 2.4` 兼容性审计报告以及 `Rimi 2.5` 回归验证与界面截图。
- 🤝 **多人与多 Agent 协同规范**
  通过根目录 [HANDOFF.md](HANDOFF.md) 与 [ITERATION_LOG.md](ITERATION_LOG.md) 统一管理任务交接、版本时间线与安全红线，适配团队成员以及 Antigravity / GPT Codex / GitHub Copilot 共同迭代。

---

## 上位机功能一览（rimi 2.4）

| 离线调参（DCE / 速度 PID） | 点位编排（A–H 关键帧与轨迹） |
| :---: | :---: |
| <img src="studio/HGLStudio-Qt/docs/lab.png" alt="离线调参" width="100%" /> | <img src="studio/HGLStudio-Qt/docs/points.png" alt="点位编排" width="100%" /> |
| **曲线与诊断（时间窗统计 / CSV 导出）** | **原始 STEP 外观（关闭装饰外壳）** |
| <img src="studio/HGLStudio-Qt/docs/diagnostics.png" alt="曲线与诊断" width="100%" /> | <img src="studio/HGLStudio-Qt/docs/bare.png" alt="原始 STEP 视图" width="100%" /> |

> 更多界面说明与 2.2 → 2.4 迭代复查记录见 [studio/HGLStudio-Qt/README.md](studio/HGLStudio-Qt/README.md)。

---

## 仓库结构

```text
Dummy_Lab/
├── README.md                          # 项目总览与快速上手（本文件）
├── HANDOFF.md                         # 协同交接单、分工规范与安全红线
├── ITERATION_LOG.md                   # 按时间正序维护的完整研发迭代总表
├── studio/
│   └── HGLStudio-Qt/                  # 主线上位机源码（rimi 2.4，PySide6 + C++ 渲染）
│       ├── main.py / viewport.py      # 主窗口、三维姿态与关节层级
│       ├── monitor.py / telemetry.py  # 只读 COM4 监视与采样诊断
│       ├── control_lab.py / panels.py # 离线调参、点位编排与界面面板
│       ├── raster.cpp / prepare.py    # 本地 C++ 光栅渲染与网格准备脚本
│       ├── test_*.py                  # 离线模型、调参、审查、内存等回归测试
│       ├── assets/ / docs/ / licenses/# 提取网格、UI 截图/复查文档与依赖许可证
│       └── firmware/inverse3-v3/      # 经济款 STM32F405 主控源码重建与中文注释
└── research_timeline/                 # 按 YYYY-MM-DD_主题 归档的研发与验证记录
    ├── 2026-09-20_学习计划与指南/
    ├── 2026-12-17_COM4实机调试/
    ├── 2026-12-17_J1单轴测试与恢复/
    ├── 2026-12-18_小宅上位机与主控分析/
    ├── 2026-12-20_rimi固件研究/
    ├── 2026-12-21_Dummy-auk分析与汉化/
    └── 2026-12-22_Rimi-2.4审计与2.5验证/
```

> 大体积原始资料包、STEP/CAD 源文件、历史 `.zip` 备份与驱动安装包不纳入 Git，保留在开发者本地归档目录中。

---

## 硬件与运动学基准（`inverse3_v3`）

- **串口配置**：`COM4`、`115200 8N1`、关闭 `DTR` / `RTS`；USB 标识 `VID 1209 / PID 0D32 / MI_00`。
- **几何常量（mm）**：`L_BASE=134`、`D_BASE=35`、`L_ARM=146`、`L_FOREARM=117`、`D_ELBOW=52`、`L_WRIST=62.5`。

| 轴 / CAN 节点 | `inverse3_v3` 取反 | 减速参数 | 软件角度范围 | 预设参考角 |
| :---: | :---: | :---: | :---: | :---: |
| J1 / 1 | 否 | 50 | −170° ~ 170° | 0° |
| J2 / 2 | 是 | 50 | −75° ~ 90° | −75° |
| J3 / 3 | 否 | 50 | 35° ~ 180° | 180° |
| J4 / 4 | 是 | 50 | −180° ~ 180° | 0° |
| J5 / 5 | 是 | 50 | −120° ~ 120° | 0° |
| J6 / 6 | 否 | 1 | −720° ~ 720° | 0° |

> [!WARNING]
> **安全边界提醒**：实机静止姿态 J2 读数为 `-75°`（与 V2 / `auk` 参考源码的 `-73°` 不同）；且固件 `STOP` 入口未直接广播电机失能。**在完成实机核验前，禁止向实机下发未经验证的运动、使能或写参数指令。** 详见 [Rimi 2.4 兼容性审查报告](research_timeline/2026-12-22_Rimi-2.4审计与2.5验证/Rimi-2.4-Audit/检查报告.md)。

---

## 快速开始

### 1. 运行上位机与离线测试

环境要求：Windows x64、`Python 3.12`、`MinGW-w64 g++`。

```powershell
cd studio\HGLStudio-Qt
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 如缺少本地 robot.npz，可从已提交的网格数据重新生成：
.\.venv\Scripts\python.exe prepare.py

# 编译 raster.dll 并打包（输出到 dist\2.4\rimi\）
.\build.cmd

# 运行全部离线回归测试（使用模拟串口，不会打开真实设备）
.\.venv\Scripts\python.exe test_offline.py
.\.venv\Scripts\python.exe test_lab.py
.\.venv\Scripts\python.exe test_review.py
.\.venv\Scripts\python.exe test_rimi.py
.\.venv\Scripts\python.exe test_memory.py
```

### 2. 复现校验 `inverse3_v3` 主控固件

环境要求：`Arm GNU Toolchain 12.3.Rel1`（`arm-none-eabi`）、`CMake 3.31.6`、`Ninja 1.13.2`。

```powershell
cd studio\HGLStudio-Qt\firmware\inverse3-v3
cmake -S firmware -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 8
python verify.py "<参考文件路径>/Core-STM32F4-fw_inverse3_v3.bin" "build/Core-STM32F4-fw.bin"
```

---

## 研发时间线索引

完整演进表请见 [ITERATION_LOG.md](ITERATION_LOG.md)，各阶段原始记录与脚本可直接查阅：

| 日期 | 阶段 | 入口 |
| --- | --- | --- |
| 2026-09-20 | 学习计划与使用指南梳理 | [2026-09-20_学习计划与指南](research_timeline/2026-09-20_学习计划与指南) |
| 2026-12-17 | COM4 首次实机只读调试与 CSV 采样 | [2026-12-17_COM4实机调试](research_timeline/2026-12-17_COM4实机调试) |
| 2026-12-17 | J1 单轴离线台架测试与恢复逻辑研究 | [2026-12-17_J1单轴测试与恢复](research_timeline/2026-12-17_J1单轴测试与恢复) |
| 2026-12-18 | 小宅上位机静态分析与离线 DH 正解交叉验证 | [2026-12-18_小宅上位机与主控分析](research_timeline/2026-12-18_小宅上位机与主控分析) |
| 2026-12-20 | rimi 固件结构与装配体核对 | [2026-12-20_rimi固件研究](research_timeline/2026-12-20_rimi固件研究) |
| 2026-12-21 | Dummy-auk 核心源码整理与中文注释 | [2026-12-21_Dummy-auk分析与汉化](research_timeline/2026-12-21_Dummy-auk分析与汉化) |
| 2026-12-22 | Rimi 2.4 兼容性审查与 2.5 回归/截图验证 | [2026-12-22_Rimi-2.4审计与2.5验证](research_timeline/2026-12-22_Rimi-2.4审计与2.5验证) |

---

## 协作方式与历史版本

- **日常协作流程**：开始任务前先 `git pull` 并阅读 [HANDOFF.md](HANDOFF.md)；功能开发建议从 `main` 拉取 `feat/...` 或 `fix/...` 分支，测试通过后提交 PR 合并，并同步更新 [ITERATION_LOG.md](ITERATION_LOG.md)。
- **历史提交存档**：仓库重组前的原 `HGLStudio-Qt` 分支已通过 Git 标签完整归档在 `archive/hglstudio-qt-legacy` 与 `v2.0.0`，可在 GitHub 的 **Tags** 页面随时查看。
- **许可与致谢**：桌面端 Qt / PySide6 / Shiboken 遵循 `LGPLv3`（见 `studio/HGLStudio-Qt/licenses/`）；主控固件工程沿用 [inverse3-v3 许可证](studio/HGLStudio-Qt/firmware/inverse3-v3/LICENSE)；运动学思路参考开源项目 [Dummy-Robot](https://github.com/peng-zhihui/Dummy-Robot) 与 `switchpi/dummy`。
