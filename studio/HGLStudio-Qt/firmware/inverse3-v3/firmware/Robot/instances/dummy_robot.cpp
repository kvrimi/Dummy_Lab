#include "communication.hpp"                    // 中注 · 引入通信接口、发送函数和数据流
#include "dummy_robot.h"                        // 中注 · 引入机械臂、夹爪与内部辅助类的声明

inline float AbsMaxOf6(DOF6Kinematic::Joint6D_t _joints, uint8_t &_index) // 中注 · 比较六轴角度差的绝对值，返回最大值，并通过引用写回轴下标
{                                               // 中注 · 开始第 4 行的代码块
    float max = -1;                             // 中注 · 初值比任何绝对值都小，第一轴即使差值为零也会入选
    for (uint8_t i = 0; i < 6; i++)             // 中注 · 遍历下标 0～5，对应 J1～J6
    {                                           // 中注 · 开始第 7 行的代码块
        if (abs(_joints.a[i]) > max)            // 中注 · 仅在严格更大时替换，因此相等时保留先遇到的轴
        {                                       // 中注 · 开始第 9 行的代码块
            max = abs(_joints.a[i]);            // 中注 · 记下最大角度差，忽略转动方向
            _index = i;                         // 中注 · 把该轴的数组下标写回调用者
        }                                       // 中注 · 结束第 10 行开启的代码块
    }                                           // 中注 · 结束第 8 行开启的代码块

    return max;                                 // 中注 · 返回最大角度差，单位为度
}                                               // 中注 · 结束第 5 行开启的代码块


DummyRobot::DummyRobot(CAN_HandleTypeDef* _hcan) : // 中注 · 用一条 CAN 总线构造整台机械臂
    hcan(_hcan)                                 // 中注 · 将传入的外设句柄保存为成员
{                                               // 中注 · 开始第 21 行的代码块
    motorJ[ALL] = new CtrlStepMotor(_hcan, 0, false, 1, -180, 180); // 中注 · 下标 0 对应广播地址，代表所有电机，机器上没有第七根关节
    motorJ[1] = new CtrlStepMotor(_hcan, 1, false, 50, -170, 170); // 中注 · BIN 0x1169A 起。J1 使用节点 1，收发方向不取反，减速比参数 50，角度范围 -170°～170°。
    motorJ[2] = new CtrlStepMotor(_hcan, 2, true, 50, -75, 90); // 中注 · BIN 0x116BC 起。J2 使用节点 2，收发方向取反，减速比参数 50，角度范围 -75°～90°。
    motorJ[3] = new CtrlStepMotor(_hcan, 3, false, 50, 35, 180); // 中注 · BIN 0x116DE 起。J3 使用节点 3，收发方向不取反，减速比参数 50，角度范围 35°～180°。
    motorJ[4] = new CtrlStepMotor(_hcan, 4, true, 50, -180, 180); // 中注 · BIN 0x11700 起。J4 使用节点 4，收发方向取反，减速比参数 50，角度范围 -180°～180°。
    motorJ[5] = new CtrlStepMotor(_hcan, 5, true, 50, -120, 120); // 中注 · BIN 0x11722 起。J5 使用节点 5，收发方向取反，减速比参数 50，角度范围 -120°～120°。
    motorJ[6] = new CtrlStepMotor(_hcan, 6, false, 1, -720, 720); // 中注 · BIN 0x11744 起。J6 使用节点 6，收发方向不取反，减速比参数 1，角度范围 -720°～720°。
    hand = new DummyHand(_hcan, 7);             // 中注 · 在同一条总线上创建节点 7 的夹爪

    dof6Solver = new DOF6Kinematic(0.134f, 0.035f, 0.146f, 0.117f, 0.052f, 0.0625f); // 中注 · BIN 0x11796～0x117B0。按米传入底座高、肩偏距、上臂长、前臂长、肘偏距、腕长，对应 134、35、146、117、52、62.5 毫米。
}                                               // 中注 · 结束第 22 行开启的代码块


DummyRobot::~DummyRobot()                       // 中注 · 对象销毁时释放构造函数申请的资源
{                                               // 中注 · 开始第 36 行的代码块
    for (int j = 0; j <= 6; j++)                // 中注 · 包含下标 0 的广播对象和六个关节
        delete motorJ[j];                       // 中注 · 释放当前电机对象

    delete hand;                                // 中注 · 释放夹爪对象
    delete dof6Solver;                          // 中注 · 释放运动学求解器
}                                               // 中注 · 结束第 37 行开启的代码块


void DummyRobot::Init()                         // 中注 · 初始化机械臂的软件状态和控制参数
{                                               // 中注 · 开始第 46 行的代码块
    SetCommandMode(DEFAULT_COMMAND_MODE);       // 中注 · 选默认可打断模式，此调用内部还会下发加速度
    SetJointSpeed(DEFAULT_JOINT_SPEED);         // 中注 · 使用当前模式的倍率设置默认速度
}                                               // 中注 · 结束第 47 行开启的代码块


void DummyRobot::Reboot()                       // 中注 · 先请求驱动重启，再复位主控
{                                               // 中注 · 开始第 53 行的代码块
    motorJ[ALL]->Reboot();                      // 中注 · 向所有驱动广播重启请求
    osDelay(500); // waiting for all joints done // 中注 · 固定等待 500 个系统节拍，未核验各轴重启结果
    HAL_NVIC_SystemReset();                     // 中注 · 触发 STM32 系统复位
}                                               // 中注 · 结束第 54 行开启的代码块

void DummyRobot::MoveJoints(DOF6Kinematic::Joint6D_t _joints) // 中注 · 把一组关节目标实际发给各驱动，限位判断在上层 MoveJ 中
{                                               // 中注 · 开始第 60 行的代码块
    for (int j = 1; j <= 6; j++)                // 中注 · 电机编号从 1 开始，角度数组从 0 开始
    {                                           // 中注 · 开始第 62 行的代码块
        motorJ[j]->SetAngleWithVelocityLimit(_joints.a[j - 1] - initPose.a[j - 1], // 中注 · 目标关节角减去上电参考角，得到要发给电机接口的相对角
                                             dynamicJointSpeeds.a[j - 1]); // 中注 · 取出本轴的速度上限，位置和速度一起发出
    }                                           // 中注 · 结束第 63 行开启的代码块
}                                               // 中注 · 结束第 61 行开启的代码块


bool DummyRobot::MoveJ(float _j1, float _j2, float _j3, float _j4, float _j5, float _j6) // 中注 · 规划关节目标。返回值表示是否接受目标，此处尚未发出位置帧
{                                               // 中注 · 开始第 70 行的代码块
    DOF6Kinematic::Joint6D_t targetJointsTmp(_j1, _j2, _j3, _j4, _j5, _j6); // 中注 · 按 J1～J6 顺序收集候选角度
    bool valid = true;                          // 中注 · 先假定六轴均在范围内

    for (int j = 1; j <= 6; j++)                // 中注 · 逐轴检查软件角度限制
    {                                           // 中注 · 开始第 75 行的代码块
        if (targetJointsTmp.a[j - 1] > motorJ[j]->angleLimitMax || // 中注 · 本轴角度高于上限，或满足下一行的条件
            targetJointsTmp.a[j - 1] < motorJ[j]->angleLimitMin) // 中注 · 本轴角度低于下限，等于边界时允许通过
            valid = false;                      // 中注 · 任一轴越界就拒绝整组目标
    }                                           // 中注 · 结束第 76 行开启的代码块

    if (valid)                                  // 中注 · 通过检查才更新速度和目标缓存
    {                                           // 中注 · 开始第 82 行的代码块
        DOF6Kinematic::Joint6D_t deltaJoints = targetJointsTmp - currentJoints; // 中注 · 各轴目标减去当前反馈，得到带方向的角度差
        uint8_t index;                          // 中注 · 接收变化最大关节的下标
        float maxAngle = AbsMaxOf6(deltaJoints, index); // 中注 · 找到绝对角度差最大的轴，尚未考虑各轴减速比
        float time = maxAngle * (float) (motorJ[index + 1]->reduction) / jointSpeed; // 中注 · 按该轴的电机侧角度与速度估算共用时间。速度为零时存在除零问题
        for (int j = 1; j <= 6; j++)            // 中注 · 用同一个时间为六轴配速
        {                                       // 中注 · 开始第 88 行的代码块
            dynamicJointSpeeds.a[j - 1] =       // 中注 · 将下一行计算的速度写入对应关节
                abs(deltaJoints.a[j - 1] * (float) (motorJ[j]->reduction) / time * 0.1f); //0~10r/s // 中注 · 折算到电机侧后取绝对值并乘经验系数 0.1。全部零位移时 time 可为零
        }                                       // 中注 · 结束第 89 行开启的代码块

        jointsStateFlag = 0;                    // 中注 · 清空上一目标的完成位，等待新反馈
        targetJoints = targetJointsTmp;         // 中注 · 正式替换目标，控制线程随后会读取它

        return true;                            // 中注 · 表示接受了这组目标
    }                                           // 中注 · 结束第 83 行开启的代码块

    return false;                               // 中注 · 越界时保留原目标并返回失败
}                                               // 中注 · 结束第 71 行开启的代码块


bool DummyRobot::MoveL(float _x, float _y, float _z, float _a, float _b, float _c) // 中注 · 将末端目标转成一组关节角。此处只解终点，没有逐点直线插补
{                                               // 中注 · 开始第 104 行的代码块
    DOF6Kinematic::Pose6D_t pose6D(_x, _y, _z, _a, _b, _c); // 中注 · 组装 XYZ 毫米和 ABC 角度
    DOF6Kinematic::IKSolves_t ikSolves{};       // 中注 · 为最多八组逆解和标志分配空间
    DOF6Kinematic::Joint6D_t lastJoint6D{};     // 中注 · 参考关节值用零初始化，并未传入当前实测角度

    dof6Solver->SolveIK(pose6D, lastJoint6D, ikSolves); // 中注 · 调用逆解计算，将候选解写入 ikSolves

    bool valid[8];                              // 中注 · 为每组候选解留一个布尔标记
    int validCnt = 0;                           // 中注 · 尚无满足限位的候选

    for (int i = 0; i < 8; i++)                 // 中注 · 遍历两种底座、两种肘部、两种手腕组合
    {                                           // 中注 · 开始第 115 行的代码块
        valid[i] = true;                        // 中注 · 先假定当前组通过。这里没有检查求解器的 solFlag

        for (int j = 1; j <= 6; j++)            // 中注 · 逐一查看这组解的六个关节
        {                                       // 中注 · 开始第 119 行的代码块
            if (ikSolves.config[i].a[j - 1] > motorJ[j]->angleLimitMax || // 中注 · 检查候选角是否超过该轴上限
                ikSolves.config[i].a[j - 1] < motorJ[j]->angleLimitMin) // 中注 · 再判断是否低于下限
            {                                   // 中注 · 开始第 122 行的代码块
                valid[i] = false;               // 中注 · 淘汰整组候选
                continue;                       // 中注 · 继续内层循环，仍会检查下一轴
            }                                   // 中注 · 结束第 123 行开启的代码块
        }                                       // 中注 · 结束第 120 行开启的代码块

        if (valid[i]) validCnt++;               // 中注 · 只有六轴均未触发越界判定才计数
    }                                           // 中注 · 结束第 116 行开启的代码块

    if (validCnt)                               // 中注 · 至少保留一组时，选取运动幅度较小的方案
    {                                           // 中注 · 开始第 132 行的代码块
        float min = 1000;                       // 中注 · 以 1000 度作为初始比较上界
        uint8_t indexConfig = 0, indexJoint = 0; // 中注 · 分别保存最佳构型编号和最大角差所在轴
        for (int i = 0; i < 8; i++)             // 中注 · 第二次遍历八组解
        {                                       // 中注 · 开始第 136 行的代码块
            if (valid[i])                       // 中注 · 跳过已淘汰的候选
            {                                   // 中注 · 开始第 138 行的代码块
                for (int j = 0; j < 6; j++)     // 中注 · 遍历候选的六个分量
                    lastJoint6D.a[j] = ikSolves.config[i].a[j]; // 中注 · 复用临时变量存放这一组候选关节角
                DOF6Kinematic::Joint6D_t tmp = currentJoints - lastJoint6D; // 中注 · 计算当前姿态与候选姿态的差
                float maxAngle = AbsMaxOf6(tmp, indexJoint); // 中注 · 用六轴中的最大绝对角差衡量这组动作的代价
                if (maxAngle < min)             // 中注 · 如果最远那一轴也比先前更近，就改选本组
                {                               // 中注 · 开始第 144 行的代码块
                    min = maxAngle;             // 中注 · 保存较小的最大角差
                    indexConfig = i;            // 中注 · 记住对应的逆解序号
                }                               // 中注 · 结束第 145 行开启的代码块
            }                                   // 中注 · 结束第 139 行开启的代码块
        }                                       // 中注 · 结束第 137 行开启的代码块

        return MoveJ(ikSolves.config[indexConfig].a[0], ikSolves.config[indexConfig].a[1], // 中注 · 取最佳构型的 J1、J2，交给关节规划
                     ikSolves.config[indexConfig].a[2], ikSolves.config[indexConfig].a[3], // 中注 · 继续传入 J3、J4
                     ikSolves.config[indexConfig].a[4], ikSolves.config[indexConfig].a[5]); // 中注 · 补上 J5、J6，返回 MoveJ 的接受结果
    }                                           // 中注 · 结束第 133 行开启的代码块

    return false;                               // 中注 · 没有通过限位检查的候选解
}                                               // 中注 · 结束第 105 行开启的代码块

void DummyRobot::UpdateJointAngles()            // 中注 · 请求驱动反馈位置，结果异步返回
{                                               // 中注 · 开始第 160 行的代码块
    motorJ[ALL]->UpdateAngle();                 // 中注 · 使用地址 0 广播角度查询
}                                               // 中注 · 结束第 161 行开启的代码块


void DummyRobot::UpdateJointAnglesCallback()    // 中注 · 收到 CAN 帧后汇总每轴的缓存和完成位
{                                               // 中注 · 开始第 166 行的代码块
    for (int i = 1; i <= 6; i++)                // 中注 · 遍历六轴，当前这一帧只可能刷新其中一部分数据
    {                                           // 中注 · 开始第 168 行的代码块
        currentJoints.a[i - 1] = motorJ[i]->angle + initPose.a[i - 1]; // 中注 · 把电机相对角加回初始角，恢复模型关节角，和第 64 行互逆

        if (motorJ[i]->state == CtrlStepMotor::FINISH) // 中注 · 判断本轴缓存状态是否为已完成
            jointsStateFlag |= (1 << i);        // 中注 · 置位第 i 位，最低位留空
        else                                    // 中注 · 运行或停止等其他状态
            jointsStateFlag &= ~(1 << i);       // 中注 · 只清除第 i 位，其余轴保持原值
    }                                           // 中注 · 结束第 169 行开启的代码块
}                                               // 中注 · 结束第 167 行开启的代码块


void DummyRobot::SetJointSpeed(float _speed)    // 中注 · 设置规划速度，参数按 0～100 范围处理
{                                               // 中注 · 开始第 180 行的代码块
    if (_speed < 0)_speed = 0;                  // 中注 · 负数压到零，后续规划并未排除零速
    else if (_speed > 100) _speed = 100;        // 中注 · 超过上限则压到 100

    jointSpeed = _speed * jointSpeedRatio;      // 中注 · 应用当前模式的速度倍率
}                                               // 中注 · 结束第 181 行开启的代码块


void DummyRobot::SetJointAcceleration(float _acc) // 中注 · 按百分比设置各驱动的加速度
{                                               // 中注 · 开始第 189 行的代码块
    if (_acc < 0)_acc = 0;                      // 中注 · 负值截到零
    else if (_acc > 100) _acc = 100;            // 中注 · 大于 100 时取 100

    for (int i = 1; i <= 6; i++)                // 中注 · 按轴读取加速度基准
        motorJ[i]->SetAcceleration(_acc / 100 * DEFAULT_JOINT_ACCELERATION_BASES.a[i - 1]); // 中注 · 百分比乘本轴基准后发送 CAN 参数帧
}                                               // 中注 · 结束第 190 行开启的代码块


void DummyRobot::CalibrateHomeOffset()          // 中注 · 校准过程会使能驱动、改变零点、运动并重启
{                                               // 中注 · 开始第 199 行的代码块
    // Disable FixUpdate, but not disable motors // 中注 · 作者提醒这里只停周期位置下发，驱动仍可能带力
    isEnabled = false;                          // 中注 · 先关闭主控的周期运动分支
    motorJ[ALL]->SetEnable(true);               // 中注 · 随后向全部驱动发送使能，软件标志与驱动状态在此不同

    // 1.Manually move joints to L-Pose [precisely] // 中注 · 注释假设已有精确的 L 形姿态，代码没有校验
    // ...                                      // 中注 · 这里没有实现等待人工确认的逻辑
    motorJ[2]->SetCurrentLimit(0.5);            // 中注 · 将 J2 电流限制设为 0.5，底层置保存位
    motorJ[3]->SetCurrentLimit(0.5);            // 中注 · 同样修改 J3 的电流限制
    osDelay(500);                               // 中注 · 等待设置生效

    // 2.Apply Home-Offset the first time       // 中注 · 第一轮把当前姿态作为参考
    motorJ[ALL]->ApplyPositionAsHome();         // 中注 · 广播应用当前位置为零点的请求
    osDelay(500);                               // 中注 · 等待 500 个节拍

    // 3.Go to Resting-Pose                     // 中注 · 接着由 L 形姿态移向收纳姿态
    initPose = DOF6Kinematic::Joint6D_t(0, 0, 90, 0, 0, 0); // 中注 · 把 L 形姿态临时当作角度偏置
    currentJoints = DOF6Kinematic::Joint6D_t(0, 0, 90, 0, 0, 0); // 中注 · 同时把反馈缓存设成相同的角度
    Resting();                                  // 中注 · 规划并下发收纳动作，内部等待完成
    osDelay(500);                               // 中注 · 追加固定延时

    // 4.Apply Home-Offset the second time      // 中注 · 第二次改写参考点
    motorJ[ALL]->ApplyPositionAsHome();         // 中注 · 广播把收纳位置设成新的零点
    osDelay(500);                               // 中注 · 固定等待，不读取零点校验值
    motorJ[2]->SetCurrentLimit(1);              // 中注 · 将 J2 限流设为 1，未恢复先前读取值
    motorJ[3]->SetCurrentLimit(1);              // 中注 · 同样设置 J3 的限流
    osDelay(500);                               // 中注 · 等待参数处理

    Reboot();                                   // 中注 · 进入驱动和主控的重启流程
}                                               // 中注 · 结束第 200 行开启的代码块


void DummyRobot::Homing()                       // 中注 · 回到预设 L 形角度，代码没有搜索限位开关
{                                               // 中注 · 开始第 232 行的代码块
    float lastSpeed = jointSpeed;               // 中注 · 暂存已经乘过倍率的速度
    SetJointSpeed(10);                          // 中注 · 临时把速度输入改为 10

    MoveJ(0, 0, 90, 0, 0, 0);                   // 中注 · 规划 J3 为 90 度、其他轴为零的姿态，未检查返回值
    MoveJoints(targetJoints);                   // 中注 · 立即发送当前目标
    while (IsMoving())                          // 中注 · 等待六个完成位齐全，这里没有超时
        osDelay(10);                            // 中注 · 每次暂停 10 个节拍以让出 CPU

    SetJointSpeed(lastSpeed);                   // 中注 · 重新调用速度设置函数，非 1 倍率下可能再次缩放
}                                               // 中注 · 结束第 233 行开启的代码块


void DummyRobot::Resting()                      // 中注 · 将机械臂移至 REST_POSE
{                                               // 中注 · 开始第 246 行的代码块
    float lastSpeed = jointSpeed;               // 中注 · 暂存已经乘过倍率的速度
    SetJointSpeed(10);                          // 中注 · 临时把速度输入改为 10

    MoveJ(REST_POSE.a[0], REST_POSE.a[1], REST_POSE.a[2], // 中注 · 取收纳姿态的前三轴作为目标
          REST_POSE.a[3], REST_POSE.a[4], REST_POSE.a[5]); // 中注 · 补齐后三轴，未检查规划是否被接受
    MoveJoints(targetJoints);                   // 中注 · 立即发送当前目标
    while (IsMoving())                          // 中注 · 等待六个完成位齐全，这里没有超时
        osDelay(10);                            // 中注 · 每次暂停 10 个节拍以让出 CPU

    SetJointSpeed(lastSpeed);                   // 中注 · 重新调用速度设置函数，非 1 倍率下可能再次缩放
}                                               // 中注 · 结束第 247 行开启的代码块


void DummyRobot::SetEnable(bool _enable)        // 中注 · 同步发出使能请求并更新主控标志
{                                               // 中注 · 开始第 261 行的代码块
    motorJ[ALL]->SetEnable(_enable);            // 中注 · 向地址 0 广播使能或失能
    isEnabled = _enable;                        // 中注 · 直接记录请求值，未等待驱动确认
}                                               // 中注 · 结束第 262 行开启的代码块

void DummyRobot::SetRGBEnable(bool _enable)     // 中注 · 设置灯效开关
{                                               // 中注 · 开始第 267 行的代码块
    isRGBEnabled = _enable;                     // 中注 · 写入 RGB 线程读取的标志
}                                               // 中注 · 结束第 268 行开启的代码块

bool DummyRobot::GetRGBEnabled()                // 中注 · 查询灯效开关
{                                               // 中注 · 开始第 272 行的代码块
    return isRGBEnabled;                        // 中注 · 返回缓存的开关值
}                                               // 中注 · 结束第 273 行开启的代码块

void DummyRobot::SetRGBMode(uint32_t mode)      // 中注 · 设置灯效样式编号
{                                               // 中注 · 开始第 277 行的代码块
    rgbMode = mode;                             // 中注 · 仅保存编号，由灯效线程使用
}                                               // 中注 · 结束第 278 行开启的代码块

uint32_t DummyRobot::GetRGBMode()               // 中注 · 读取灯效样式
{                                               // 中注 · 开始第 282 行的代码块
    return rgbMode;                             // 中注 · 返回已保存的编号
}                                               // 中注 · 结束第 283 行开启的代码块

void DummyRobot::UpdateJointPose6D()            // 中注 · 从当前关节角更新末端位姿
{                                               // 中注 · 开始第 287 行的代码块
    dof6Solver->SolveFK(currentJoints, currentPose6D); // 中注 · 运行正运动学，位置输出为米，姿态角已是度
    currentPose6D.X *= 1000; // m -> mm         // 中注 · 将 X 从米换算为毫米
    currentPose6D.Y *= 1000; // m -> mm         // 中注 · 将 Y 从米换算为毫米
    currentPose6D.Z *= 1000; // m -> mm         // 中注 · 将 Z 从米换算为毫米
}                                               // 中注 · 结束第 288 行开启的代码块


bool DummyRobot::IsMoving()                     // 中注 · 由完成位估计是否还在运动
{                                               // 中注 · 开始第 296 行的代码块
    return jointsStateFlag != 0b1111110;        // 中注 · 只有第 1～6 位全为 1 才视为完成，缺反馈也会被判为未结束
}                                               // 中注 · 结束第 297 行开启的代码块


bool DummyRobot::IsEnabled()                    // 中注 · 查询主控保存的使能标志
{                                               // 中注 · 开始第 302 行的代码块
    return isEnabled;                           // 中注 · 仅返回本地状态，不能证明驱动是否有力矩
}                                               // 中注 · 结束第 303 行开启的代码块


void DummyRobot::SetCommandMode(uint32_t _mode) // 中注 · 根据数字切换指令模式
{                                               // 中注 · 开始第 308 行的代码块
    if (_mode < COMMAND_TARGET_POINT_SEQUENTIAL || // 中注 · 排除小于第一个模式编号的输入
        _mode > COMMAND_MOTOR_TUNING)           // 中注 · 排除大于最后一个模式编号的输入
        return;                                 // 中注 · 无效时直接退出，保留原模式

    commandMode = static_cast<CommandMode>(_mode); // 中注 · 把合法整数转换成枚举并保存

    switch (commandMode)                        // 中注 · 按模式调整速度倍率和加速度
    {                                           // 中注 · 开始第 316 行的代码块
        case COMMAND_TARGET_POINT_SEQUENTIAL:   // 中注 · 顺序点位模式与下一种模式共用设置
        case COMMAND_TARGET_POINT_INTERRUPTABLE: // 中注 · 可打断模式也执行下两行
            jointSpeedRatio = 1;                // 中注 · 速度倍率设为 1，现有 jointSpeed 尚未重算
            SetJointAcceleration(DEFAULT_JOINT_ACCELERATION_LOW); // 中注 · 下发低档加速度百分比
            break;                              // 中注 · 结束这组模式处理
        case COMMAND_CONTINUES_TRAJECTORY:      // 中注 · 连续轨迹模式
            SetJointAcceleration(DEFAULT_JOINT_ACCELERATION_HIGH); // 中注 · 下发高档加速度百分比
            jointSpeedRatio = 0.3;              // 中注 · 把后续速度输入乘以 0.3
            break;                              // 中注 · 结束轨迹模式设置
        case COMMAND_MOTOR_TUNING:              // 中注 · 调参模式
            break;                              // 中注 · 此处不再改变速度或加速度
    }                                           // 中注 · 结束第 317 行开启的代码块
}                                               // 中注 · 结束第 309 行开启的代码块


DummyHand::DummyHand(CAN_HandleTypeDef* _hcan, uint8_t // 中注 · 构造夹爪，接收 CAN 句柄和节点编号
_id) :                                          // 中注 · 续接节点编号并进入初始化列表
    nodeID(_id), hcan(_hcan)                    // 中注 · 保存地址和总线指针
{                                               // 中注 · 开始第 335 行的代码块
    txHeader =                                  // 中注 · 开始设置该对象共用的 CAN 帧头
        {                                       // 中注 · 开始第 337 行的代码块
            .StdId = 0,                         // 中注 · 标准标识符先置零，发送前按节点和命令填写
            .ExtId = 0,                         // 中注 · 扩展标识符清零，本帧不使用它
            .IDE = CAN_ID_STD,                  // 中注 · 选择 11 位标准标识符
            .RTR = CAN_RTR_DATA,                // 中注 · 选择携带数据的帧类型
            .DLC = 8,                           // 中注 · 规定载荷长 8 字节，未改写的字节会沿用缓冲区内容
            .TransmitGlobalTime = DISABLE       // 中注 · 关闭控制器附加全局时间的选项
        };                                      // 中注 · 结束第 338 行开启的定义或初始化
}                                               // 中注 · 结束第 336 行开启的代码块


void DummyHand::SetAngle(float _angle)          // 中注 · 设置夹爪目标角
{                                               // 中注 · 开始第 349 行的代码块
    if (_angle > 30)_angle = 30;                // 中注 · 实现中上限固定为 30 度，和头文件中的 45 不同
    if (_angle < 0)_angle = 0;                  // 中注 · 负值截为 0

    uint8_t mode = 0x02;                        // 中注 · 夹爪的角度命令码为 2
    txHeader.StdId = 7 << 7 | mode;             // 中注 · 固定使用 7 号节点，并未读取 nodeID 成员

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_angle;         // 中注 · 用无符号字节指针读取 _angle 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置夹爪角度
}                                               // 中注 · 结束第 350 行开启的代码块


void DummyHand::SetMaxCurrent(float _val)       // 中注 · 限制夹爪电流
{                                               // 中注 · 开始第 366 行的代码块
    if (_val > 1)_val = 1;                      // 中注 · 输入上限为 1
    if (_val < 0)_val = 0;                      // 中注 · 输入下限为 0

    uint8_t mode = 0x01;                        // 中注 · 夹爪的电流命令码为 1
    txHeader.StdId = 7 << 7 | mode;             // 中注 · 同样使用固定地址 7

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置夹爪电流上限
}                                               // 中注 · 结束第 367 行开启的代码块


void DummyHand::SetEnable(bool _enable)         // 中注 · 通过调整限流实现夹爪开关
{                                               // 中注 · 开始第 383 行的代码块
    if (_enable)                                // 中注 · 如果要求启用夹爪
        SetMaxCurrent(maxCurrent);              // 中注 · 写入成员中保存的最大电流
    else                                        // 中注 · 请求关闭时
        SetMaxCurrent(0);                       // 中注 · 将限流设成零
}                                               // 中注 · 结束第 384 行开启的代码块


uint32_t DummyRobot::CommandHandler::Push(const std::string &_cmd) // 中注 · 把一条文本命令放入实时系统的消息队列
{                                               // 中注 · 开始第 392 行的代码块
    osStatus_t status = osMessageQueuePut(commandFifo, _cmd.c_str(), 0U, 0U); // 中注 · 立即尝试入队。队列固定复制 64 字节，短字符串的可读长度需留意
    if (status == osOK)                         // 中注 · 检查队列是否接收成功
        return osMessageQueueGetSpace(commandFifo); // 中注 · 返回剩余槽位数量

    return 0xFF; // failed                      // 中注 · 入队失败时用 255 作为错误标志
}                                               // 中注 · 结束第 393 行开启的代码块


void DummyRobot::CommandHandler::EmergencyStop() // 中注 · 软件停止流程，未在这里广播驱动失能
{                                               // 中注 · 开始第 402 行的代码块
    context->MoveJ(context->currentJoints.a[0], context->currentJoints.a[1], context->currentJoints.a[2], // 中注 · 将前三轴的当前缓存角当作新目标
                   context->currentJoints.a[3], context->currentJoints.a[4], context->currentJoints.a[5]); // 中注 · 后三轴也保持原位，可能触发零位移规划
    context->MoveJoints(context->targetJoints); // 中注 · 把规划后的目标立刻下发
    context->isEnabled = false;                 // 中注 · 停止主控周期下发，未调用 SetEnable(false)
    ClearFifo();                                // 中注 · 清除还没处理的命令
}                                               // 中注 · 结束第 403 行开启的代码块


std::string DummyRobot::CommandHandler::Pop(uint32_t timeout) // 中注 · 从队列取出一条命令
{                                               // 中注 · 开始第 412 行的代码块
    osStatus_t status = osMessageQueueGet(commandFifo, strBuffer, nullptr, timeout); // 中注 · 最多等 timeout 个节拍，返回状态保存在 status

    return std::string{strBuffer};              // 中注 · 未检查 status 就按零结尾字符串读取缓冲区
}                                               // 中注 · 结束第 413 行开启的代码块


uint32_t DummyRobot::CommandHandler::GetSpace() // 中注 · 查询队列还能放多少条命令
{                                               // 中注 · 开始第 420 行的代码块
    return osMessageQueueGetSpace(commandFifo); // 中注 · 返回空槽位数量
}                                               // 中注 · 结束第 421 行开启的代码块


uint32_t DummyRobot::CommandHandler::ParseCommand(const std::string &_cmd) // 中注 · 根据当前模式和首字符解释一条已出队的指令
{                                               // 中注 · 开始第 426 行的代码块
    uint8_t argNum;                             // 中注 · 保存 sscanf 成功读取的字段数

    switch (context->commandMode)               // 中注 · 依据机械臂当前模式分流
    {                                           // 中注 · 开始第 430 行的代码块
        case COMMAND_TARGET_POINT_SEQUENTIAL:   // 中注 · 顺序点位与下一模式共用解析代码
        case COMMAND_CONTINUES_TRAJECTORY:      // 中注 · 连续轨迹也走下面的等待逻辑
            if (_cmd[0] == '>' || _cmd[0] == '&') // 中注 · 这两个前缀都以六个关节角为目标
            {                                   // 中注 · 开始第 434 行的代码块
                float joints[6];                // 中注 · 暂存六个关节角
                float speed;                    // 中注 · 可选的第七项是速度

                if (_cmd[0] == '>')             // 中注 · 识别大于号前缀
                    argNum = sscanf(_cmd.c_str(), ">%f,%f,%f,%f,%f,%f,%f", joints, joints + 1, joints + 2, // 中注 · 按逗号分隔读取前三轴，sscanf 的返回值是解析成功数
                                    joints + 3, joints + 4, joints + 5, &speed); // 中注 · 继续提供后三轴和可选速度的写入地址
                if (_cmd[0] == '&')             // 中注 · 识别与号前缀
                    argNum = sscanf(_cmd.c_str(), "&%f,%f,%f,%f,%f,%f,%f", joints, joints + 1, joints + 2, // 中注 · 用另一种前缀读取同样的字段
                                    joints + 3, joints + 4, joints + 5, &speed); // 中注 · 补齐后三轴和可选速度的存储地址
                if (argNum == 6)                // 中注 · 只有六个数时沿用原速度
                {                               // 中注 · 开始第 445 行的代码块
                    context->MoveJ(joints[0], joints[1], joints[2], // 中注 · 用前三轴开始构造关节目标
                                   joints[3], joints[4], joints[5]); // 中注 · 补上后三轴，调用结果未判断
                } else if (argNum == 7)         // 中注 · 七个数时还要更新速度
                {                               // 中注 · 开始第 449 行的代码块
                    context->SetJointSpeed(speed); // 中注 · 先应用新速度
                    context->MoveJ(joints[0], joints[1], joints[2], // 中注 · 再使用新速度规划前三轴和下一行的参数
                                   joints[3], joints[4], joints[5]); // 中注 · 补齐后三轴，未判断 MoveJ 的返回值
                }                               // 中注 · 结束第 450 行开启的代码块
                // Trigger a transmission immediately, in case IsMoving() returns false // 中注 · 作者希望在检查完成位前先把目标发出去
                context->MoveJoints(context->targetJoints); // 中注 · 即使字段数不对或规划失败，也可能重新发送旧目标

                while (context->IsMoving() && context->IsEnabled()) // 中注 · 在未完成且软件仍使能时等待，没有超时判断
                    osDelay(5);                 // 中注 · 每轮让出 5 个节拍
                Respond(*usbStreamOutputPtr, "ok"); // 中注 · 向 USB 回应，不能据此证明目标有效或已经到位
                Respond(*uart4StreamOutputPtr, "ok"); // 中注 · 还会向 UART4 发送相同回应
            } else if (_cmd[0] == '@')          // 中注 · 识别以末端位姿为目标的命令
            {                                   // 中注 · 开始第 462 行的代码块
                float pose[6];                  // 中注 · 存储 XYZ 和 ABC 六个值
                float speed;                    // 中注 · 存储可选速度

                argNum = sscanf(_cmd.c_str(), "@%f,%f,%f,%f,%f,%f,%f", pose, pose + 1, pose + 2, // 中注 · 解析目标位置的三个分量
                                pose + 3, pose + 4, pose + 5, &speed); // 中注 · 继续解析三个角度和可选速度
                if (argNum == 6)                // 中注 · 六项时使用已有速度
                {                               // 中注 · 开始第 469 行的代码块
                    context->MoveL(pose[0], pose[1], pose[2], pose[3], pose[4], pose[5]); // 中注 · 通过逆解规划关节目标，未检查返回值
                } else if (argNum == 7)         // 中注 · 第七个数存在时使用指定速度
                {                               // 中注 · 开始第 472 行的代码块
                    context->SetJointSpeed(speed); // 中注 · 更新速度
                    context->MoveL(pose[0], pose[1], pose[2], pose[3], pose[4], pose[5]); // 中注 · 把六个参数交给逆运动学和关节规划
                }                               // 中注 · 结束第 473 行开启的代码块
                Respond(*usbStreamOutputPtr, "ok"); // 中注 · 立即回应 USB，此分支没有等待到位
                Respond(*uart4StreamOutputPtr, "ok"); // 中注 · 同时回应 UART4
            }                                   // 中注 · 结束第 463 行开启的代码块

            break;                              // 中注 · 结束顺序或连续模式处理

        case COMMAND_TARGET_POINT_INTERRUPTABLE: // 中注 · 可打断模式，后续命令可以直接覆盖当前目标
            if (_cmd[0] == '>' || _cmd[0] == '&') // 中注 · 这两个前缀都以六个关节角为目标
            {                                   // 中注 · 开始第 484 行的代码块
                float joints[6];                // 中注 · 暂存六个关节角
                float speed;                    // 中注 · 可选的第七项是速度

                if (_cmd[0] == '>')             // 中注 · 识别大于号前缀
                    argNum = sscanf(_cmd.c_str(), ">%f,%f,%f,%f,%f,%f,%f", joints, joints + 1, joints + 2, // 中注 · 按逗号分隔读取前三轴，sscanf 的返回值是解析成功数
                                    joints + 3, joints + 4, joints + 5, &speed); // 中注 · 继续提供后三轴和可选速度的写入地址
                if (_cmd[0] == '&')             // 中注 · 识别与号前缀
                    argNum = sscanf(_cmd.c_str(), "&%f,%f,%f,%f,%f,%f,%f", joints, joints + 1, joints + 2, // 中注 · 用另一种前缀读取同样的字段
                                    joints + 3, joints + 4, joints + 5, &speed); // 中注 · 补齐后三轴和可选速度的存储地址
                if (argNum == 6)                // 中注 · 只有六个数时沿用原速度
                {                               // 中注 · 开始第 495 行的代码块
                    context->MoveJ(joints[0], joints[1], joints[2], // 中注 · 用前三轴开始构造关节目标
                                   joints[3], joints[4], joints[5]); // 中注 · 补上后三轴，调用结果未判断
                } else if (argNum == 7)         // 中注 · 七个数时还要更新速度
                {                               // 中注 · 开始第 499 行的代码块
                    context->SetJointSpeed(speed); // 中注 · 先应用新速度
                    context->MoveJ(joints[0], joints[1], joints[2], // 中注 · 再使用新速度规划前三轴和下一行的参数
                                   joints[3], joints[4], joints[5]); // 中注 · 补齐后三轴，未判断 MoveJ 的返回值
                }                               // 中注 · 结束第 500 行开启的代码块
                Respond(*usbStreamOutputPtr, "ok"); // 中注 · 立即回应 USB，此处未等待六轴完成
                Respond(*uart4StreamOutputPtr, "ok"); // 中注 · 同步回应 UART4
            } else if (_cmd[0] == '@')          // 中注 · 识别以末端位姿为目标的命令
            {                                   // 中注 · 开始第 507 行的代码块
                float pose[6];                  // 中注 · 存储 XYZ 和 ABC 六个值
                float speed;                    // 中注 · 存储可选速度

                argNum = sscanf(_cmd.c_str(), "@%f,%f,%f,%f,%f,%f,%f", pose, pose + 1, pose + 2, // 中注 · 解析目标位置的三个分量
                                pose + 3, pose + 4, pose + 5, &speed); // 中注 · 继续解析三个角度和可选速度
                if (argNum == 6)                // 中注 · 六项时使用已有速度
                {                               // 中注 · 开始第 514 行的代码块
                    context->MoveL(pose[0], pose[1], pose[2], pose[3], pose[4], pose[5]); // 中注 · 通过逆解规划关节目标，未检查返回值
                } else if (argNum == 7)         // 中注 · 第七个数存在时使用指定速度
                {                               // 中注 · 开始第 517 行的代码块
                    context->SetJointSpeed(speed); // 中注 · 更新速度
                    context->MoveL(pose[0], pose[1], pose[2], pose[3], pose[4], pose[5]); // 中注 · 把六个参数交给逆运动学和关节规划
                }                               // 中注 · 结束第 518 行开启的代码块
                Respond(*usbStreamOutputPtr, "ok"); // 中注 · 立即回应 USB，此分支没有等待到位
                Respond(*uart4StreamOutputPtr, "ok"); // 中注 · 同时回应 UART4
            }                                   // 中注 · 结束第 508 行开启的代码块
            break;                              // 中注 · 跳出可打断模式分支

        case COMMAND_MOTOR_TUNING:              // 中注 · 电机调参模式
            break;                              // 中注 · 不处理这里的点位指令
    }                                           // 中注 · 结束第 431 行开启的代码块

    return osMessageQueueGetSpace(commandFifo); // 中注 · 返回队列剩余容量
}                                               // 中注 · 结束第 427 行开启的代码块


void DummyRobot::CommandHandler::ClearFifo()    // 中注 · 清空未执行命令
{                                               // 中注 · 开始第 535 行的代码块
    osMessageQueueReset(commandFifo);           // 中注 · 重置整个队列，不会撤销已经发送的 CAN 帧
}                                               // 中注 · 结束第 536 行开启的代码块


void DummyRobot::TuningHelper::SetTuningFlag(uint8_t _flag) // 中注 · 选择参与正弦调试的轴
{                                               // 中注 · 开始第 541 行的代码块
    tuningFlag = _flag;                         // 中注 · 保存掩码，最低位对应 J1
}                                               // 中注 · 结束第 542 行开启的代码块


void DummyRobot::TuningHelper::Tick(uint32_t _timeMillis) // 中注 · 按传入的毫秒间隔推进正弦波
{                                               // 中注 · 开始第 547 行的代码块
    time += PI * 2 * frequency * (float) _timeMillis / 1000.0f; // 中注 · 累加弧度相位，增量等于 2π × 频率 × 秒数
    float delta = amplitude * sinf(time);       // 中注 · 把正弦值乘幅度得到相对角度

    for (int i = 1; i <= 6; i++)                // 中注 · 遍历六个驱动
        if (tuningFlag & (1 << (i - 1)))        // 中注 · 检查第 i−1 位，与完成标记使用的位序不同
            context->motorJ[i]->SetAngle(delta); // 中注 · 直接发送相对角，绕过 MoveJ 的目标限位检查
}                                               // 中注 · 结束第 548 行开启的代码块


void DummyRobot::TuningHelper::SetFreqAndAmp(float _freq, float _amp) // 中注 · 修改正弦调试频率和幅值
{                                               // 中注 · 开始第 558 行的代码块
    if (_freq > 5)_freq = 5;                    // 中注 · 频率输入最高 5 Hz
    else if (_freq < 0.1) _freq = 0.1;          // 中注 · 最低 0.1 Hz
    if (_amp > 50)_amp = 50;                    // 中注 · 角度幅值最高 50 度
    else if (_amp < 1) _amp = 1;                // 中注 · 最低 1 度

    frequency = _freq;                          // 中注 · 保存截断后的频率
    amplitude = _amp;                           // 中注 · 保存截断后的振幅
}                                               // 中注 · 结束第 559 行开启的代码块
