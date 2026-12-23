# Rimi · 经济款 inverse3_v3 主控逆向重建参考工程（资料固件 · 非官方源码）

> **重要归类声明**：本工程属于 **[资料固件（参考与逆向推导）](../../../../firmware/02_资料固件_参考与逆向推导/README.md)**，**不是小宅官方提供的原厂源码**。本机唯一可信官方固件资料为小宅经济款烧录二进制 `Core-STM32F4-fw_inverse3_v3.bin`（官方无源码，详见 **[01_本机固件_唯一可信BIN](../../../../firmware/01_本机固件_唯一可信BIN/README.md)**）。

> 下文的逐字节校验仅针对原版。`DUMMY_P0_OFFLINE` 默认关闭，原版仍含审计报告列出的风险。离线改进版请运行 [p0/check.ps1](p0/check.ps1)，详见[复现步骤与判读](../../../../research_timeline/2026-12-22_固件P0离线验证/README.md)。禁止把这两个构建产物用于实机调试。

**从源码构建的主控 BIN 与指定参考文件逐字节一致。** 两份文件长度均为 337,816 字节，SHA-256 均为 `488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db`。校验对象是资料包中的 `Core-STM32F4-fw_inverse3_v3.bin`，没有读回实物 Flash。

公开底本为 [switchpi/dummy 的 auk 分支](https://gitee.com/switchpi/dummy/tree/auk/firmware/dummy-ref-core-fw)，主控目录 Git 树标识为 `87e8da1fbafd0f75b80692fa98dd4e52ef20abae`。目标取自[经济款发布目录](https://gitee.com/vipzms/dummy-for-classmates-version/tree/master/%E7%BB%8F%E6%B5%8E%E6%AC%BE%E5%9B%BA%E4%BB%B6)。原版工程的 MPU6050.hpp 与 mpu6050.hpp 内容相同，Windows 下合并为一个文件。

重建可以复现机器码。作者原本的注释、变量名、源码写法和具体构建环境无法凭机器码唯一确定。代码沿用公开工程的命名，中文解释由本次补写。文件夹内只有主控工程及校验资料，电机驱动板内部固件属于另一个工程。

## 先看这三处变化

[核心差异.diff](核心差异.diff) 去掉了新增行尾注释，便于查看实际程序变化。文件偏移均从 BIN 第一个字节起算。

1. [dummy_robot.cpp 第 23～32 行](firmware/Robot/instances/dummy_robot.cpp#L23) 配置电机与几何模型。
2. [dummy_robot.h 第 107～112 行](firmware/Robot/instances/dummy_robot.h#L107) 定义参考角、速度和加速度。[第 205～209 行](firmware/Robot/instances/dummy_robot.h#L205) 是尚未规划时的速度参数与灯效开关。
3. [ascii_protocol.cpp 第 36～44 行](firmware/UserApp/protocols/ascii_protocol.cpp#L36) 补回 USB 感叹号命令中对 OPEN、CLOSE 的子串匹配。原镜像 0x14514～0x145E0 分别传入 30° 和 0°，回应文本为 `30 ok` 与 `0 ok`。UART4 没有复制这两个分支。夹爪动作会下发到节点 7，回复不表示实测到位。

### 六个关节

| 关节 | auk 取反 → 经济款 | 减速参数变化 | 经济款软件角度范围 | 预设角 | 构造参数起点 |
|---|---|---|---|---:|---|
| J1 | 是 → 否 | 30 → 50 | −170°～170° | 0° | 0x1169A |
| J2 | 否 → 是 | 30 → 50 | −75°～90° | −75° | 0x116BC |
| J3 | 是 → 否 | 30 → 50 | 35°～180° | 180° | 0x116DE |
| J4 | 否 → 是 | 24 → 50 | −180°～180° | 0° | 0x11700 |
| J5 | 是 → 是 | 30 → 50 | −120°～120° | 0° | 0x11722 |
| J6 | 是 → 否 | 50 → 1 | −720°～720° | 0° | 0x11744 |

这里的取反描述主控怎样转换符号。J5 在两个版本中都取反，J6 的 1 是固件换算参数。表格不能单独证明实物安装方向、机械极限或实际减速机构。

### 几何与初值

| 项目 | auk | 经济款 | 文件偏移 |
|---|---|---|---|
| 底座高、肩偏距、上臂长、前臂长、肘偏距、腕长，单位 mm | 109、35、146、115、52、72 | 134、35、146、117、52、62.5 | 0x11796～0x117B0 传参，0x11840～0x11854 逆序常量 |
| J2 参考角与下限 | −73° | −75° | 0x11800、0x11820 |
| 默认规划速度输入 | 30 | 80 | 0x117FC |
| 低档加速度占基准比例 | 30% | 5% | 0x117F4 |
| 启动时六轴速度参数 | 全为 1 | 前三轴 0.5，后三轴 1.5 | 0x1163A～0x1165E |
| 主控使能标志、灯效开关 | 假、假 | 假、真 | 0x1163E、0x11662 |

速度参数初值在规划后会被改写。低档加速度的六轴基准仍为 150、100、200、200、200、200。参考角同时用于初始化当前角、目标角与位置偏置，刚开机显示的数值可能来自该预设。

## 怎样跟读

逐行中文注释覆盖下方 14 个应用、接口与控制文件，共 2701 行，2279 个非空行。第三方库、自动生成的外设配置和通用底层驱动保留原文。

| 阅读顺序 | 文件 | 观察点 |
|---|---|---|
| 1 | [main.cpp](firmware/UserApp/main.cpp#L157) · [common_inc.h](firmware/UserApp/common_inc.h) · [freertos_inc.h](firmware/UserApp/freertos_inc.h) | 应用入口 0x13804 创建任务。TIM7 请求 200 Hz，控制线程 0x13258 按模式下发目标或查询位置。 |
| 2 | [ascii_protocol.cpp](firmware/UserApp/protocols/ascii_protocol.cpp) · [cmd_protocol.cpp](firmware/UserApp/protocols/cmd_protocol.cpp) | USB 文本入口 0x13F90，UART4 文本入口 0x13ABC，另有 Fibre 对象树。 |
| 3 | [dummy_robot.cpp](firmware/Robot/instances/dummy_robot.cpp#L426) · [dummy_robot.h](firmware/Robot/instances/dummy_robot.h) | 解析命令 0x12768，MoveJ 0x11A04，MoveL 0x11D00，实际发出关节指令的 MoveJoints 在 0x119CC。 |
| 4 | [ctrl_step.cpp](firmware/Robot/actuators/ctrl_step/ctrl_step.cpp#L259) · [ctrl_step.hpp](firmware/Robot/actuators/ctrl_step/ctrl_step.hpp) · [can_protocol.cpp](firmware/UserApp/protocols/can_protocol.cpp#L17) | 发送换算 0xFCD4，CAN 回调 0x14618，单轴反馈 0xFD4C，六轴汇总 0x11FEC。 |
| 5 | [6dof_kinematic.cpp](firmware/Robot/algorithms/kinematic/6dof_kinematic.cpp#L85) · [6dof_kinematic.h](firmware/Robot/algorithms/kinematic/6dof_kinematic.h) | 正解 0xFF58、逆解 0x10688。求解器内部使用米与弧度，注意接口中的单位转换。 |
| 6 | [rgb.cpp](firmware/Bsp/gpio/rgb.cpp) · [rgb.hpp](firmware/Bsp/gpio/rgb.hpp) | 灯效选择与 DMA 传输。默认灯效开关和电机使能是两个独立字段。 |

**以 J3 为例**　假设模型目标为 172.8°，参考角为 180°，则相对角为 −7.2°。J3 不取反，电机位置参数等于 −7.2 ÷ 360 × 50，即 −1 圈。反馈时按相反次序计算，−1 ÷ 50 × 360 + 180 得 172.8°。这里只做数值演算。

## 复核构建

本次使用 Windows、[Arm GNU Toolchain 12.3.Rel1](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) 的 mingw-w64-i686-arm-none-eabi 版本、CMake 3.31.6 和 Ninja 1.13.2。工具链 ZIP 的 SHA-256 为 `d52888bf59c5262ebf3e6b19b9f9e6270ecb60fd218cf81a4e793946e805a654`。其他编译器和构建模式可能产生不同的机器码。以下命令只编译与比较，需先让上述工具位于 PATH 中。

```powershell
cmake -S firmware -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 8
python verify.py "参考文件路径/Core-STM32F4-fw_inverse3_v3.bin" "build/Core-STM32F4-fw.bin"
```

[verify.py](verify.py) 只读取两个本地文件。先确认参考文件指纹，再直接检查全部字节。相同返回 0，有差异返回 1，参考版本不符时停止。参考 BIN 不在交付包中，也不参与编译或链接。

**复现链接布局**　[链接脚本](firmware/STM32F405RGTx_FLASH.ld) 按参考镜像的次序排列工具链自带的数学库和 C 库目标节，保留原有存储区地址。[CMakeLists.txt](firmware/CMakeLists.txt) 提前解析 `_svfprintf_r`，使共享字符串按一致次序合并，并跟踪链接脚本依赖。两处调整用来在当前工具链上重现镜像，不能推断作者也采用同样写法。构建未嵌入原 BIN，也没有在链接后修补字节。实际比较结果见 [校验记录](校验记录.txt)。

## 使用边界

- 该工程保持参考版本行为。软件 STOP 入口 0x12684 尝试按当前角规划、清队列并改变主控标志，未直接广播失能。不要将这个标志当成硬件断电确认。
- [MoveJ 第 87～91 行](firmware/Robot/instances/dummy_robot.cpp#L87) 对零速度、全轴零位移没有独立保护。部分命令分支忽略规划失败结果，旧目标有可能继续被下发。回位等待没有超时。
- 链接器报告 ELF 有一个同时具读写执行权限的 LOAD 段。链接报告给出 RAM 45,872 字节、CCMRAM 65,536 字节、FLASH 337,816 字节。CCMRAM 的链接占用不等于运行时堆全部耗尽。
- 本次未连接设备、使能电机、写参数或烧录。镜像一致性只覆盖主控软件，不验证实机接线、机械装配、驱动板固件及其保护功能。

