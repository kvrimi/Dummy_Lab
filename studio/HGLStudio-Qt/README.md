# rimi 2.6

rimi 是为 Dummy 六轴机械臂制作的 Windows 姿态工作台。支持只读监视与离线操控两种模式，以及三维姿态、点位编排、离线 DCE 与速度 PID 调参和曲线诊断。

[经济款核对与整改记录](docs/review-2.2.md) · [控制器核查与操作指南](docs/control.md) · [统一仓库](https://github.com/kvrimi/Dummy_Lab)

[经济款 inverse3_v3 主控源码与中文注释](firmware/inverse3-v3/) · [对比 auk 的代码改动](firmware/inverse3-v3/核心差异.diff) · [构建校验记录](firmware/inverse3-v3/校验记录.txt)

主控工程独立构建，沿用[固件许可证](firmware/inverse3-v3/LICENSE)。重建镜像与资料包中的参考 BIN 逐字节一致，未进行实机验证。运行上位机无需编译或烧录固件。

## 运行

- 从源码运行时，首次按[源码构建](#源码构建)准备本目录的 `.venv`、`robot.npz` 和 `raster.dll`，以后双击 `run.cmd`。
- 使用 Windows x64 运行包时，双击 `rimi.exe`，请保留同目录的 `_internal` 文件夹。无需安装 Python 或浏览器。

## 双模式操作

1. **只读模式**是启动默认模式。未连接时显示示意姿态，连接后显示主控回读，断开后保留最后一次有效采样并标为冻结。可旋转视角、核对姿态、查看曲线和导出采样。三个阶段均锁定关节角、点位、轨迹和调参操作。
2. **操控模式**仅供离线模拟。断开监视后手动切换，即可编辑关节角、编排点位、回放轨迹或调整 DCE / PID。模拟执行前在“三维姿态”页点击“使能(模拟)”。操控模式禁用串口连接，使用独立的离线姿态，切回只读会恢复原来的只读画面。
3. **MoveJ** 使用六轴目标角。**MoveL** 使用末端目标位姿，通过阻尼最小二乘法（DLS）求出目标关节角，再按关节角插值。该模拟不保证末端沿直线运动。预览指令只在本地显示。
4. **点位序列**在“点位编排”页保存 A–H 点位后，点击“模拟执行点位”。可在“三维姿态”页用“急停”中断模拟并锁存。点击“解急停”后仍需重新模拟使能。切回只读模式会停止模拟运动并取消模拟使能。

**实机控制指令始终锁定。** 使能、失能和急停按钮只作用于模拟器。界面急停、断开监视或关闭程序均不能作为实机已失能的依据。

![rimi 2.6 未连接时的只读模式](docs/readonly-2.6.png)

![rimi 2.6 操控模式与点位编排](docs/control-2.6.png)

以下历史截图与复查记录来自早期版本。[2.4 姿态视图](docs/preview.png) · [2.4 内存复查与测试](docs/review-2.4.md) · [2.3 代码复查记录](docs/review-2.3.md)

## 2.4 内存优化

- 保留 rimi 字标、静态渐变背景和三维视角交互。两个三维窗口共用一份只读模型，隐藏页面时释放图层缓存。
- “曲线与诊断”按时间窗计算统计值，长记录绘图保留各轴极值。角度与时间保持双精度，CSV 导出逐行写入。
- 已结束的会话和导入的记录可以通过“移除记录”释放内存。未导出数据在确认移除后会丢失。此操作不会删除原始文件，也不能移除正在监视的会话。
- 保留已有点位、参数 JSON 格式与经济款串口协议。程序不自动丢弃历史记录，退出前请导出需要的记录。

## 经济款适配

- 按指定的 inverse3_v3 主控文件固定参数。连接时核对当前在场的 USB 接口，程序无法自动识别板上固件。只读监视没有停止电机的能力。
- 缺轴可能仍返回六个角。每轴标明同初值、未知或越界，原始记录与仿真轨迹分开。只读数据、冻结帧、历史校验和导入轨迹不能直接采点。在操控模式中可点击“L 形示例”恢复离线编辑。
- “曲线与诊断”可导入原始 CSV，切换不同会话，导出完整记录和关节–位姿–关节三帧核对结果。单次读超时与整组核对超时分别计时。
- 原生 Qt 界面使用浅紫工作区、渐变面板和深色导航。支持四页切换，机身与装饰件只调整显示配色。

## 工作区

- **点位编排**　复制姿态到 A–H，逐点编辑、排序、设置时间，保存 JSON 或生成离线轨迹。
- **离线调参**　位置 DCE 与速度 PID 分开设置。先记录对照再调一项，观察模拟响应和限幅变化。参数示例不代表实机设置。
- **曲线与诊断**　查看关节角、差分速度和采样间隔，筛选时间窗后导出 CSV。实机连接期间不允许回放点位。

![离线调参](docs/lab.png)

![点位编排](docs/points.png)

![曲线与诊断](docs/diagnostics.png)

## 外观与视图

- 左下角“装饰外壳”默认打开，随时切换查看原始 STEP 外观。大臂电机罩、肘部罩、前臂饰板、腕部壳、底座盖和关节装饰都只用于上位机显示。未修改原始装配文件，未设计实体安装结构，也没有做碰撞、载荷或干涉验证。
- 左键旋转，右键平移，滚轮缩放。打开“固件轴线”查看橙色运动链和青色转轴。“设为参考”冻结橙色模型，再调整模拟角或连接只读监视，屏幕显示两姿态末端距离。
- 初始姿态 [0,0,90,0,0,0] 只用于展示。使用经济款固件几何常量 134、35、146、117、52、62.5 mm，沿用 1.1 版的轴心、方向、外观网格对齐及 15 mm 示意底脚。J1–J6 直接使用回读角，无额外取反、偏置或减速比换算。未核实现场固件版本和机械零位。
- 模型自检对照 501 组关节角，历史帧校验使用此前一组静态样本。通过仅证明计算相符，不能判断实物装配和轴向。
- 可播放示例、记录关键帧、导入导出 CSV。每行首列为递增秒数或 ISO 时间。无表头时固定按 J1 到 J6 排列。有表头时首列可用 time、time_s 或 timestamp，其余列用 J1 到 J6 或 J1_deg 到 J6_deg，允许调换顺序。示教帧间隔 2 秒，线性插值，无动力学、限速或碰撞检查。断开监视后保留原轨迹。各次采样仅保留在内存中，退出前请导出。

## 只读监视

程序启动不打开串口。右上角连接后有二次确认，仅允许匹配 USB 身份的 COM4，115200 8N1，DTR 和 RTS 关闭。打开端口仍可能导致设备复位，请先确保机构固定，运动范围无人并能立即断电。关闭其他串口软件。断开监视不会停机。

串口只发 `#GETJPOS` 和 `#GETLPOS`，不提供实机使能、控制或写参数入口。核对主控位姿会在坐标查询前后分别读角，差值超过 0.02° 则放弃比较。异常断开后保留最后收到的姿态，并标为冻结。无法判断每个电机是否在线、已使能或传动打滑。未用真实设备测试本版。

![关闭外壳](docs/bare.png)

## 源码构建

需要 Windows x64、Python 3.12 和 MinGW-w64 g++。在 `Dummy_Lab` 根目录打开 PowerShell。若 `python --version` 与 3.12 不符，创建虚拟环境时请用 Python 3.12 的完整路径。

```powershell
cd studio\HGLStudio-Qt
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -E -s prepare.py
g++ -std=c++17 -O3 -static -shared -s raster.cpp -o raster.dll
.\run.cmd
```

在 `studio/HGLStudio-Qt/` 执行六项离线回归。串口访问由测试替身接管或禁用，`test_dual_mode.py` 还会检查模式互斥、运动规划、逆解、急停锁存和实机控制指令锁定。

```powershell
.\.venv\Scripts\python.exe -E -s test_offline.py
.\.venv\Scripts\python.exe -E -s test_lab.py
.\.venv\Scripts\python.exe -E -s test_review.py
.\.venv\Scripts\python.exe -E -s test_rimi.py
.\.venv\Scripts\python.exe -E -s test_memory.py
.\.venv\Scripts\python.exe -E -s test_dual_mode.py
```

- 启动和打包脚本仅使用本目录 `.venv` 中的解释器。虚拟环境和生成的资源均由 Git 忽略，换工作副本后需重新准备。
- 如需打包，关闭上位机后执行 `.\build.cmd`。脚本会在缺少 `robot.npz` 时从 `assets/step-mesh.json.gz` 生成网格，重新编译 `raster.dll`，并生成 `dist\2.6\rimi\rimi.exe`。
- `main.py`、`viewport.py` 和 `raster.cpp` 分别负责 Qt 控件、关节层级及本地渲染。`control_sim.py` 负责离线规划和安全联锁，`monitor.py` 仅提供两种位置查询。
- 本项目为独立的本地适配，参考 [Dummy-Robot](https://github.com/peng-zhihui/Dummy-Robot) 的运动学思路。模型来自自备的 DummyHGL 装配体，未授予第三方素材的再分发许可。

Qt、PySide6、Shiboken 为动态依赖，使用 LGPLv3 开源发行版。可替换 _internal 下的兼容库。对应上游源码见 https://download.qt.io/archive/qt/6.8/6.8.3/ 和 https://download.qt.io/official_releases/QtForPython/ 。相关许可见 licenses。
