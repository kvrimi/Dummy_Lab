# rimi 2.6 主动控制代码审查与离线修复报告

2026-12-23 · `fix/antigravity-control-audit` · 负责：Antigravity

## 1. 背景与现场已确认条件

用户现场确认：**在装上减速器后**，上位机只读模式默认勾选“装配轴向”（`MOUNT_AXIS = (1, -1, -1, 1, -1, -1)`，即 `J2 / J3 / J5 / J6` 相对启动姿态反向绘制）时，三维模型转动方向与实物机械臂一致。

基于该现场结论与 `inverse3_v3` 主控固件源码交叉审查，得出以下核心边界与软件整改项。

## 2. 核心硬件/固件极性结论（P0 实机解锁前置阻断）

1. **驱动板无方向配置，极性位于主控固件**：`CtrlStepMotor`（`ctrl_step.hpp`）无驱动侧方向翻转命令，收发统一由主控 `dummy_robot.cpp` 第 24–29 行的 `inverseDirection` 控制，且下发与回读严格互逆。
2. **禁止仅靠上位机翻转符号控制当前板载固件**：
   - `J2` 启动参考角 `-75°`（主控限位 `[-75°, +90°]`），`J3` 启动参考角 `180°`（主控限位 `[+35°, +180°]`），均位于非对称软限位端点。
   - 实物从收纳 `[0, -75, 180, 0, 0, 0]` 抬至 L 形 `[0, 0, 90, 0, 0, 0]` 时，当前极性相反的板载固件对应的内部角度为 `J2 = -150°`、`J3 = +270°`，会被固件 `MoveJ` 软限位 100% 拒绝；反之若直接发送 `&0,0,90,0,0,0` 或 `!HOME` / `!CALIBRATION`，实物 `J2` 与 `J3` 会向折叠硬限位反方向驱动。
3. **统一路线**：上位机 `操控模式` 保持标准物理 DH 坐标系不变；在 `ControlSimulator` 中新增 `FIRMWARE_POLARITY_VERIFIED = False` 双重硬锁。实机放行前必须在固件侧统一翻转 `J2 / J3 / J5 / J6` 的 `inverseDirection` 并实测核对 `J6` 带减速器后的真实减速比参数。

## 3. 本次修复的上位机主动控制代码缺陷

| 编号 | 审查发现 | 修复措施 |
| --- | --- | --- |
| P1-1 | 已使能状态下拖动滑块改变 `view.q` 后，切换到 `MoveL` 或执行 `模拟执行点位` 混用 `view.q` 与 `sim.current_q`，导致起点错位与首段跳变 | 未使能时 `sim.current_q` 跟随离线姿态；已使能时滑块仅作目标预览，`MoveL` 位姿同步与 `execute_points_sim` 统一以 `sim.current_q` 为起点并显式传入 `from_q` |
| P1-2 | 右下角“轨迹仿真”回放（`playTimer`）及预设按钮未受 `急停` 锁存约束，且与 `simTimer` 未互斥 | `editable()`、`home()`、`resting()`、`demo()`、`clear()`、`start()`、`scrub()` 与点位页预览/回放全部受 `sim.estop` 锁存拦截；两套定时器启动前互相停止 |
| P1-3 | `MoveJ` 仅生成 6 参数帧（固件忽略上位机速度）；`MoveL` 预览依赖原版固件漏检 `solFlag` 的 `@MoveL`；协议帧混用转义字面量 `'\\n'` | 新增 `build_wire_command()` 输出真实 `\n` 结尾字节并附带第 7 参数速度（`&j1..j6,speed\n`），`format_command()` 仅作 UI 转义展示；`prepare_move_l()` 本地逆解校验后统一生成安全 `&MoveJ` 关节帧 |
| P2-1 | `solve_ik_dls()` 在浮点收敛后才 `round(x, 2)`，未复核两位小数截断误差，且无近奇异单步翻腕跳变限制 | 两位小数截断后重算正运动学位置/姿态误差，并增加 `max_joint_jump_deg = 60°` 单步关节跳变拦截 |

## 4. 离线验证命令与结果

在 `studio/HGLStudio-Qt/` 下使用独立 `.venv` 执行：

```powershell
.\.venv\Scripts\python.exe -E -s -m pip check
.\.venv\Scripts\python.exe -E -s test_offline.py
.\.venv\Scripts\python.exe -E -s test_lab.py
.\.venv\Scripts\python.exe -E -s test_review.py
.\.venv\Scripts\python.exe -E -s test_rimi.py
.\.venv\Scripts\python.exe -E -s test_memory.py
.\.venv\Scripts\python.exe -E -s test_dual_mode.py
.\.venv\Scripts\python.exe -E -s build.py
```

六项离线回归（含 100% / 125% / 150% 缩放对比度检查、新增的 7 参数帧校验、急停全路径拦截、草稿与使能起点隔离、逆解跳变保护及双重实机 TX 硬锁）全部通过，并已重新构建 `dist\2.6\rimi\rimi.exe` 及完成包内模块复测。全程未连接实机。
