# 同系源码阅读路线

这里链接的是本机已有的源码。压缩包若移到其他电脑，外部文件链接需要恢复相同的资料目录。教学版自身可以独立运行。原始工程可参考 [Dummy-Robot](https://github.com/peng-zhihui/Dummy-Robot) 和 [switchpi/Dummy](https://gitee.com/switchpi/dummy)。没有确认这两个公开工程中存在与指定经济款 BIN 完全一致的提交。

## 从哪个文件看起

**第一遍先看数据怎么流动。** 任同学资料中已经有一份 [中文注释版 dummy_robot.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/Dummy 源码注释/dummy_robot.cpp>)。从第 205 行开始看，找出更新的是哪个数组。再回到第 36 行查看对象是在哪里构造的。下面表格的行号来自可读工程，和注释版行号不同。

|顺序|文件及行号|带着问题读|
|---|---|---|
|1|[dummy_robot.h](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Robot/instances/dummy_robot.h>) 107、115–117|为什么要同时保存当前角、目标角和初始角？|
|2|[dummy_robot.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Robot/instances/dummy_robot.cpp>) 20–32、160–178|公共查询对象和六个电机分别做什么？换算值在哪里加初值？|
|3|[can_protocol.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/UserApp/protocols/can_protocol.cpp>) 17–38|怎么从一条 CAN 消息里分出电机编号和消息类型？|
|4|[ctrl_step.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Robot/actuators/ctrl_step/ctrl_step.cpp>) 267–282|除以减速参数与方向取反发生在哪一层？|
|5|[ascii_protocol.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/UserApp/protocols/ascii_protocol.cpp>) 40–53、152–165|两种查询分别使用哪组数据，哪一种要先算正解？|
|6|[6dof_kinematic.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Robot/algorithms/kinematic/6dof_kinematic.cpp>) 84–179|如何组合旋转、位移并转换为欧拉角？|

**第二遍看程序什么时候运行。** 从 [Core/Src/main.c](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Core/Src/main.c>) 第 78 行开始，看到第 142 行启动内核，然后切到 [freertos.c](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Core/Src/freertos.c>) 第 157–164 行。默认任务进入 [UserApp/main.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/UserApp/main.cpp>) 第 157 行的 `Main()`，第 183、191 行附近创建两个任务。再读同一文件的下列函数。

- 第 20 行的周期任务会等待通知，参考工程第 123 行的定时器回调负责唤醒它。每次唤醒时按运行状态决定工作内容。经济款 0x13258 可见类似的循环和分支，但不能仅凭函数结构断言两者时钟配置相同。
- 第 54 行的命令任务在队列上等待。它负责解析待处理的命令。上面的两个只读查询可以在 ASCII 处理函数中直接得到回复，不必将每条查询都理解成排队执行的运动。
- CAN 消息到达时有单独的接收回调。读一条串口返回值，和等待六个电机在同一时刻采样，是两件不同的事。

## 主控怎样计划动作，驱动板怎样跟踪

这里只讲参考源码，没有在教学程序中加入动作或参数下发。

- [MoveJ](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Robot/instances/dummy_robot.cpp>) 第 70–101 行。先检查六个关节目标的范围，再计算目标和当前关节角的差。参考实现按最大关节角差所在轴估计共同时间，再给其他轴分配速度，最后保存目标。这个估算没有证明其他减速参数下的轴都能满足速度约束。
- 同一文件第 104–157 行的 `MoveL` 先调用逆解，逐组检查候选姿态，比较每一组相对当前姿态的最大关节变化量，把变化较小的有效解交给 `MoveJ`。从这段函数本身不能推出工具末端全程严格沿直线运动。逆解入口位于 [6dof_kinematic.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/Robot/algorithms/kinematic/6dof_kinematic.cpp>) 第 182 行。
- [42 驱动参考工程的 motor.cpp](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-42motor-fw/Ctrl/Motor/motor.cpp>) 第 7、29、115–139 行可看周期和模式分派，第 352、382 行可分别看速度 PID 和位置 DCE。这里的输入是驱动板内部的目标和测量值。桌面程序的三维显示不会替代这些控制循环。没有将参考增益当成现有驱动板参数。

## 为什么不能照搬参考工程的常数

|配置|任同学本地参考源码|指定经济款 BIN|
|---|---|---|
|J1 至 J6 取反位|1、0、1、0、1、1|0、1、0、1、1、0|
|J1 至 J6 减速参数|30、30、30、24、30、50|50、50、50、50、50、1|
|初始 J2|−73°|−75°|
|构造器六个尺寸，mm|109、35、146、115、52、72|134、35、146、117、52、62.5|

[稚晖君本地原版构造函数](<../../Dummy资料/Dummy-Robot-main/Dummy-Robot-main/2.Firmware/Core-STM32F4-fw/Robot/instances/dummy_robot.cpp>) 第 23–32 行也可对比。比如原版 J1 减速参数为 50，和上表参考工程的 30 不同。这正是区分来源的原因。

## 从源码到 BIN

打开参考工程的 [CMakeLists.txt](<../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw/CMakeLists.txt>)。第 7–13 行指定 ARM 交叉工具链，第 32 行指定 Cortex-M4 与 Thumb，第 95 行设置链接脚本，第 104 行构建 ELF，第 109–111 行从 ELF 导出 HEX 和 BIN。编译器把 C/C++ 转为目标指令，链接器按芯片内存布局安排代码和数据，再由 objcopy 导出烧录镜像。这个流程说明了为什么拿到 BIN 后还能读出指令和常数，却很难找回作者的注释和工程结构。经济款原作者的确切编译器版本与构建选项尚未确认。

回到 [教学主线](README.md) 或打开 [指定 BIN 的指令摘录](assembly.md)。

