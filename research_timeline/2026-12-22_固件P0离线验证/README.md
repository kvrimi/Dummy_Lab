# inverse3_v3 固件 P0 离线调试

`fix/codex-firmware-p0` 从 `main` 的 `c57b686` 分出。对照[审计报告第 5 节](../2026-12-22_Rimi-2.4审计与2.5验证/Rimi-2.4-Audit/检查报告.md)复现四项问题。全程未打开串口、未连接实体 CAN、未烧录。rimi 2.6 仍为 `REAL_TX_LOCKED = True`。

**本次结论仅覆盖离线逻辑。整机带电联调和运动放行仍被阻断。** 还没有来自实际驱动器的状态、速度单位、停止距离和失能证据。

## 跟着调试

在仓库根目录用 PowerShell 运行以下命令。现有工作副本已备好工具，脚本不联网。构建与模拟产物在固件目录的 `build/` 下，不入库。

```powershell
.\studio\HGLStudio-Qt\firmware\inverse3-v3\p0\check.ps1
```

1. **先看原版。** [reference_probe.py](../../studio/HGLStudio-Qt/firmware/inverse3-v3/p0/reference_probe.py) 只接受已知摘要的 BIN。模拟器将设置电机使能、下发位置和队列重置调用截住。看到 `Reference` 行中出现旧目标和 NaN 说明原始缺陷已复现。
2. **再看模拟驱动。** [test_motion.cpp](../../studio/HGLStudio-Qt/firmware/inverse3-v3/p0/test_motion.cpp) 用记录器接收 [motion.hpp](../../studio/HGLStudio-Qt/firmware/inverse3-v3/p0/motion.hpp) 的输出。检查以下四项结果。只在记录器中允许模拟使能和提交运动。
3. **最后看 ARM 结果。** [elf_probe.py](../../studio/HGLStudio-Qt/firmware/inverse3-v3/p0/elf_probe.py) 读取改进版 ELF 的符号及加载段，在 Cortex-M4 模拟器执行应用初始化、单轮轮询、CAN 回调和 ASCII 入口。输出末行应为 `PASS locked ARM ELF` 开头。断言失败时先检查工具版本、构建目录和输入文件，保留锁定。

| 审计问题 | 复现结果 | 改进版与通过判据 |
|---|---|---|
| 首次使能沿用目标 | J1 当前为 12°，使能后目标仍为 0° | 记录器先对齐到 12°，首次时钟检查无位置输出。缺轴、过期、轴间时间差过大、未完成均拒绝。锁定 ELF 拒绝使能 |
| STOP 走位置路径 | 6 次位置调用后清队列，无失能调用 | 清计划、撤销软件使能、锁存，绕开位置规划。模拟 HAL 只收到标准 ID `0x01`、8 字节全零的广播失能请求。邮箱满与 HAL 失败均返回错误，受理返回 `disable requested unconfirmed`，不自动解锁 |
| 混轴速度放大和零位移 | J1 增加 1° 时参数 8，加入 J6 增加 2° 后变 200，零位移产生六个 NaN | 相同合成约束下两次 J1 峰值均为 8.000 转/秒，混轴时 J6 为 0.320 转/秒。零位移不发包。固定种子 10,000 组逐轴速度、加速度及位移检查通过 |
| 失败复用旧目标和误报成功 | J1 先给 1° 后给 171°，失败后仍保留 1° 和速度 8 | 单个待发计划只消费一次。错字段、越界、忙、姿态漂移及发送失败均不重放。`planned`、`submitted`、`reached` 分开，提交后六轴都有更新、完成标志和位置匹配才报告到位 |

### 如何理解测试值

关节角差乘减速比再除以 360 得电机侧转数 `d`。三角速度曲线采用六轴共同的时长 `T`，每轴满足 `T ≥ 2d/v` 且 `T ≥ 2√(d/a)`。示例采用每轴 10 转/秒、1000 转/秒² 和 80% 速度，仅验证公式。原版参数 8 与模拟值 8 数字相同，未确认 CAN 速度字段的单位或驱动是否能执行这种轨迹。没有将这些数值写入板端限值。

模拟窗口为反馈年龄 50 ms、轴间时间差 15 ms、主机超时 250 ms、动作超时 5 s、到位容差 0.01°。测试覆盖计时回绕、丢轴、非有限值、迟到心跳、发送前姿态变化、计划时长超过窗口、过期反馈被新帧覆盖等情形。模拟心跳仅供测试。上述窗口都需要台架数据重新评估。

### 板端边界

- 原版 `build/original/Core-STM32F4-fw.bin` 为 337,816 字节，SHA-256 为 `488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db`。仅比对资料基准，未读回实机。默认 CMake 选项仍构建此版本。
- 显式 `-DDUMMY_P0_OFFLINE=ON` 构建 `build/p0/Dummy-P0-offline.elf`。不导出 BIN 或 HEX。链接器仍提示 LOAD 段 RWX，需在发布前审查链接布局。ELF 本身也不得烧录。
- [board.cpp](../../studio/HGLStudio-Qt/firmware/inverse3-v3/p0/board.cpp) 替代原版应用和电机控制入口。限值表为空，板端使能和运动提交均固定拒绝。未接入旧版电机对象、可写 Fibre 端点、MoveL、回零、调参、屏显和原应用其他外设功能。保留只读序列号、位置查询和停止请求。测试用 MoveJ 要求六个角度及显式百分比，拒绝额外字段。
- 仅采信 CAN1 标准数据帧中节点 1–6 的 `0x23` 回复，按原固件方向和减速比换算。要求长度 5–8 字节、完成位 0 或 1，仍需核实真实帧格式。按单次查询复制快照，连续两次查询可能来自不同采样时刻。模拟初始姿态为 `0 -75 180 0 0 0`，正解回复 `80.82 0.00 175.56 180.00 75.00 180.00`。轮询在仅剩一个发送邮箱时让出该邮箱。模拟未覆盖完整 RTOS 调度、总线仲裁、驱动应答和掉电。
- 上位机 `test_offline.py`、`test_lab.py`、`test_review.py`、`test_rimi.py`、`test_memory.py`、`test_dual_mode.py` 使用本仓库 `.venv` 离屏重跑，6/6 通过，无跳过。只读查询白名单和实机 TX 锁均保留。

## 另一台电脑如何复现

使用上位机 `.venv` 的 Python 3.12，准备 Arm GNU Toolchain 12.3.Rel1、CMake 3.31.6、Ninja 1.13.2 和 MinGW g++ 16.2.0。编译工具放入 PATH，脚本也会优先查找当前工作副本的 `build/tools`。首次准备模拟依赖时，在固件目录运行以下命令。使用其他工具链时应先复核 ELF 符号、HAL 结构布局以及参考 BIN 摘要。

```powershell
..\..\.venv\Scripts\python.exe -E -s -m pip install --target build/audit unicorn==2.1.4 pyelftools==0.33
.\p0\check.ps1
```

## 装机前仍需确认

1. 先核对驱动板型号、版本、反馈格式、速度和加速度单位、逐轴限值、制动及失能反馈。保留 J2 静止读数 -75° 与参考值 -73° 的差异，不能靠修改初值消除。
2. 先设计独立于上位机和通信链路的停机及能量隔离方案，确认重力负载有可靠机械支撑。失能可能造成关节下落。一般风险背景见 [OSHA 机器人系统安全指南](https://www.osha.gov/otm/section-4-safety-hazards/chapter-4)。
3. 另行评审隔离台架方案，核验驱动实际失能、失联、断电、异常重启和首次使能时的行为。主控的成功回复不能证明电机已停稳。未确认这些条件前，继续离线调试，不进行整机带电试动。
