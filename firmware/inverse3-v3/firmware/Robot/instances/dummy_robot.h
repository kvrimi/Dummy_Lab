#ifndef REF_STM32F4_FW_DUMMY_ROBOT_H            // 中注 · 检查本头文件的保护宏，防止被重复展开
#define REF_STM32F4_FW_DUMMY_ROBOT_H            // 中注 · 定义头文件保护宏，同一编译单元再次包含时将跳过正文

#include "algorithms/kinematic/6dof_kinematic.h" // 中注 · 引入正逆运动学及其数据结构
#include "actuators/ctrl_step/ctrl_step.hpp"    // 中注 · 引入CAN 步进驱动的封装
#include "string"                               // 中注 · 引入C++ 标准字符串类型
#define ALL 0                                   // 中注 · 用 ALL 作为数组下标 0 的别名，表示广播

/*                                              // 中注 · 下方整张表只是注释，没有执行写参操作
  |   PARAMS   | `current_limit` | `acceleration` | `dce_kp` | `dce_kv` | `dce_ki` | `dce_kd` | // 中注 · 列顺序为限流、加速度及 DCE 的 Kp、Kv、Ki、Kd
  | ---------- | --------------- | -------------- | -------- | -------- | -------- | -------- | // 中注 · 表头和数据的分隔行
  | **Joint1** | 2               | 30             | 1000     | 80       | 200      | 250      | // 中注 · J1 的参考参数行，Kp 为 1000，Kd 为 250，不会自动写入驱动
  | **Joint2** | 2               | 30             | 1000     | 80       | 200      | 200      | // 中注 · J2 的参考参数行，Kp 为 1000，Kd 为 200，不会自动写入驱动
  | **Joint3** | 2               | 30             | 1500     | 80       | 200      | 250      | // 中注 · J3 的参考参数行，Kp 为 1500，Kd 为 250，不会自动写入驱动
  | **Joint4** | 2               | 30             | 1000     | 80       | 200      | 250      | // 中注 · J4 的参考参数行，Kp 为 1000，Kd 为 250，不会自动写入驱动
  | **Joint5** | 2               | 30             | 1000     | 80       | 200      | 250      | // 中注 · J5 的参考参数行，Kp 为 1000，Kd 为 250，不会自动写入驱动
  | **Joint6** | 2               | 30             | 1000     | 80       | 200      | 250      | // 中注 · J6 的参考参数行，Kp 为 1000，Kd 为 250，不会自动写入驱动
 */                                             // 中注 · 参数表注释结束


class DummyHand                                 // 中注 · 定义夹爪的通信和控制接口
{                                               // 中注 · 开始第 21 行的代码块
public:                                         // 中注 · 后续成员可从类的外部使用
    uint8_t nodeID = 7;                         // 中注 · 默认使用节点 7
    float maxCurrent = 0.7;                     // 中注 · 启用夹爪时使用的最大电流设定


    DummyHand(CAN_HandleTypeDef* _hcan, uint8_t _id); // 中注 · 构造时传入 CAN 句柄和夹爪编号


    void SetAngle(float _angle);                // 中注 · 请求指定夹爪角度
    void SetMaxCurrent(float _val);             // 中注 · 设置夹爪电流上限
    void SetEnable(bool _enable);               // 中注 · 通过电流上限控制夹爪开关


    // Communication protocol definitions       // 中注 · 定义可通过 Fibre 对象协议访问的接口
    auto MakeProtocolDefinitions()              // 中注 · 生成当前对象的接口清单，注册时不会执行这些动作
    {                                           // 中注 · 开始第 37 行的代码块
        return make_protocol_member_list(       // 中注 · 将下面的函数、属性或子对象组合成一份协议清单
            make_protocol_function("set_angle", *this, &DummyHand::SetAngle, "angle"), // 中注 · 将公开名 set_angle 绑定到 SetAngle
            make_protocol_function("set_enable", *this, &DummyHand::SetEnable, "enable"), // 中注 · 将公开名 set_enable 绑定到 SetEnable
            make_protocol_function("set_current_limit", *this, &DummyHand::SetMaxCurrent, "current") // 中注 · 将公开名 set_current_limit 绑定到 SetMaxCurrent
        );                                      // 中注 · 结束协议成员列表的构造并返回
    }                                           // 中注 · 结束第 38 行开启的代码块


private:                                        // 中注 · 后续成员仅供类自身及其友元访问
    CAN_HandleTypeDef* hcan;                    // 中注 · 保存总线指针
    uint8_t canBuf[8];                          // 中注 · 夹爪帧的八字节缓存，这里没有显式清零
    CAN_TxHeaderTypeDef txHeader;               // 中注 · 保存夹爪发送帧头
    float minAngle = 0;                         // 中注 · 声明最小角为零
    float maxAngle = 45;                        // 中注 · 成员上限为 45，实际 SetAngle 却使用 30
};                                              // 中注 · 结束第 22 行开启的定义或初始化


class DummyRobot                                // 中注 · 总控类管理六个关节、夹爪、运动学和命令队列
{                                               // 中注 · 开始第 56 行的代码块
public:                                         // 中注 · 后续成员可从类的外部使用
    explicit DummyRobot(CAN_HandleTypeDef* _hcan); // 中注 · 显式构造防止把 CAN 指针隐式转换成机械臂对象
    ~DummyRobot();                              // 中注 · 析构时释放动态创建的对象


    enum CommandMode                            // 中注 · 定义四种处理运动命令的方式
    {                                           // 中注 · 开始第 63 行的代码块
        COMMAND_TARGET_POINT_SEQUENTIAL = 1,    // 中注 · 模式 1，顺序处理关节点位
        COMMAND_TARGET_POINT_INTERRUPTABLE,     // 中注 · 模式 2，可用新目标打断之前的目标
        COMMAND_CONTINUES_TRAJECTORY,           // 中注 · 模式 3，连续轨迹分支
        COMMAND_MOTOR_TUNING                    // 中注 · 模式 4，按掩码输出调试波形
    };                                          // 中注 · 结束第 64 行开启的定义或初始化


    class TuningHelper                          // 中注 · 负责产生正弦目标的内部辅助类
    {                                           // 中注 · 开始第 72 行的代码块
    public:                                     // 中注 · 后续成员可从类的外部使用
        explicit TuningHelper(DummyRobot* _context) : context(_context) // 中注 · 记住所属的机械臂对象
        {                                       // 中注 · 开始第 75 行的代码块
        }                                       // 中注 · 结束第 76 行开启的代码块

        void SetTuningFlag(uint8_t _flag);      // 中注 · 选择要参与调试的轴
        void Tick(uint32_t _timeMillis);        // 中注 · 给定经过的毫秒数，更新正弦相位并发位置
        void SetFreqAndAmp(float _freq, float _amp); // 中注 · 配置调试频率和幅度


        // Communication protocol definitions   // 中注 · 定义可通过 Fibre 对象协议访问的接口
        auto MakeProtocolDefinitions()          // 中注 · 生成当前对象的接口清单，注册时不会执行这些动作
        {                                       // 中注 · 开始第 85 行的代码块
            return make_protocol_member_list(   // 中注 · 将下面的函数、属性或子对象组合成一份协议清单
                make_protocol_function("set_tuning_freq_amp", *this, // 中注 · 暴露调整频率及幅度的接口
                                       &TuningHelper::SetFreqAndAmp, "freq", "amp"), // 中注 · 绑定到本对象的 SetFreqAndAmp，并声明两个参数名
                make_protocol_function("set_tuning_flag", *this, // 中注 · 暴露选轴接口
                                       &TuningHelper::SetTuningFlag, "flag") // 中注 · 将 flag 交给设置位掩码的方法
            );                                  // 中注 · 结束协议成员列表的构造并返回
        }                                       // 中注 · 结束第 86 行开启的代码块


    private:                                    // 中注 · 后续成员仅供类自身及其友元访问
        DummyRobot* context;                    // 中注 · 指回所属机械臂
        float time = 0;                         // 中注 · 实际累加的是相位，单位弧度
        uint8_t tuningFlag = 0;                 // 中注 · 默认没有选中任何轴
        float frequency = 1;                    // 中注 · 频率初值 1 Hz
        float amplitude = 1;                    // 中注 · 角度幅值初始为 1 度
    };                                          // 中注 · 结束第 73 行开启的定义或初始化
    TuningHelper tuningHelper = TuningHelper(this); // 中注 · 为当前机械臂创建调试助手，this 指向当前对象


    // This is the pose when power on.          // 中注 · 原作者将下面的姿态当作通电时的参考
    const DOF6Kinematic::Joint6D_t REST_POSE = {0, -75, 180, 0, 0, 0}; // 中注 · BIN 0x11572～0x115A2。J2 预设 −75°、J3 预设 180°，这组值也用来初始化当前角、目标角和参考角。
    const float DEFAULT_JOINT_SPEED = 80;  // degree/s // 中注 · BIN 0x117FC。规划速度输入初值为 80，随后受模式倍率影响，不能解释为所有轴实测速度。
    const DOF6Kinematic::Joint6D_t DEFAULT_JOINT_ACCELERATION_BASES = {150, 100, 200, 200, 200, 200}; // 中注 · 依次保存 J1～J6 的加速度基准
    const float DEFAULT_JOINT_ACCELERATION_LOW = 5;    // 0~100 // 中注 · BIN 0x117F4。低档使用各轴加速度基准的 5%。
    const float DEFAULT_JOINT_ACCELERATION_HIGH = 100;  // 0~100 // 中注 · 高档使用各轴基准的 100%
    const CommandMode DEFAULT_COMMAND_MODE = COMMAND_TARGET_POINT_INTERRUPTABLE; // 中注 · 默认允许新指令打断旧目标


    DOF6Kinematic::Joint6D_t currentJoints = REST_POSE; // 中注 · 当前关节角缓存初值来自预设姿态
    DOF6Kinematic::Joint6D_t targetJoints = REST_POSE; // 中注 · 目标角同样从收纳姿态开始
    DOF6Kinematic::Joint6D_t initPose = REST_POSE; // 中注 · 保存模型关节角与电机相对角之间的偏置
    DOF6Kinematic::Pose6D_t currentPose6D = {}; // 中注 · 初始化末端位置、角度和姿态矩阵缓存
    volatile uint8_t jointsStateFlag = 0b00000000; // 中注 · 用第 1～6 位表示六个完成标志，volatile 本身不保证线程同步
    CommandMode commandMode = DEFAULT_COMMAND_MODE; // 中注 · 保存当前工作模式
    CtrlStepMotor* motorJ[7] = {nullptr};       // 中注 · 下标 0 用于广播，1～6 存放各轴指针，初值均为空
    DummyHand* hand = {nullptr};                // 中注 · 夹爪指针先置空，稍后由构造函数创建


    void Init();                                // 中注 · 配置默认模式与速度
    bool MoveJ(float _j1, float _j2, float _j3, float _j4, float _j5, float _j6); // 中注 · 按度输入六关节目标，检查限位并计算各轴速度
    bool MoveL(float _x, float _y, float _z, float _a, float _b, float _c); // 中注 · 根据末端位姿求关节目标
    void MoveJoints(DOF6Kinematic::Joint6D_t _joints); // 中注 · 将目标转换为相对角并逐轴发送
    void SetJointSpeed(float _speed);           // 中注 · 设置规划速度输入
    void SetJointAcceleration(float _acc);      // 中注 · 按百分比下发各轴加速度
    void UpdateJointAngles();                   // 中注 · 广播请求驱动上报位置
    void UpdateJointAnglesCallback();           // 中注 · 收到帧后刷新六轴角度和完成位
    void UpdateJointPose6D();                   // 中注 · 通过正运动学更新末端缓存
    void Reboot();                              // 中注 · 重启驱动和主控
    void SetEnable(bool _enable);               // 中注 · 请求全体电机使能或失能
    void SetRGBEnable(bool _enable);            // 中注 · 设置灯效开关
    bool GetRGBEnabled();                       // 中注 · 读取灯效开关
    void SetRGBMode(uint32_t mode);             // 中注 · 切换灯效编号
    uint32_t GetRGBMode();                      // 中注 · 读取灯效编号
    void CalibrateHomeOffset();                 // 中注 · 执行带动作和零点修改的校准流程
    void Homing();                              // 中注 · 回到 L 形姿态
    void Resting();                             // 中注 · 回到收纳姿态
    bool IsMoving();                            // 中注 · 根据完成标志推断是否仍在运动
    bool IsEnabled();                           // 中注 · 查询主控本地使能标志
    void SetCommandMode(uint32_t _mode);        // 中注 · 改变指令模式并配置加速度等参数


    // Communication protocol definitions       // 中注 · 定义可通过 Fibre 对象协议访问的接口
    auto MakeProtocolDefinitions()              // 中注 · 生成当前对象的接口清单，注册时不会执行这些动作
    {                                           // 中注 · 开始第 149 行的代码块
        return make_protocol_member_list(       // 中注 · 将下面的函数、属性或子对象组合成一份协议清单
            make_protocol_function("calibrate_home_offset", *this, &DummyRobot::CalibrateHomeOffset), // 中注 · 将公开名 calibrate_home_offset 绑定到 CalibrateHomeOffset
            make_protocol_function("homing", *this, &DummyRobot::Homing), // 中注 · 将公开名 homing 绑定到 Homing
            make_protocol_function("resting", *this, &DummyRobot::Resting), // 中注 · 将公开名 resting 绑定到 Resting
            make_protocol_object("joint_1", motorJ[1]->MakeProtocolDefinitions()), // 中注 · 挂接子对象 joint_1 的可访问接口
            make_protocol_object("joint_2", motorJ[2]->MakeProtocolDefinitions()), // 中注 · 挂接子对象 joint_2 的可访问接口
            make_protocol_object("joint_3", motorJ[3]->MakeProtocolDefinitions()), // 中注 · 挂接子对象 joint_3 的可访问接口
            make_protocol_object("joint_4", motorJ[4]->MakeProtocolDefinitions()), // 中注 · 挂接子对象 joint_4 的可访问接口
            make_protocol_object("joint_5", motorJ[5]->MakeProtocolDefinitions()), // 中注 · 挂接子对象 joint_5 的可访问接口
            make_protocol_object("joint_6", motorJ[6]->MakeProtocolDefinitions()), // 中注 · 挂接子对象 joint_6 的可访问接口
            make_protocol_object("joint_all", motorJ[ALL]->MakeProtocolDefinitions()), // 中注 · 挂接子对象 joint_all 的可访问接口
            make_protocol_object("hand", hand->MakeProtocolDefinitions()), // 中注 · 挂接子对象 hand 的可访问接口
            make_protocol_function("reboot", *this, &DummyRobot::Reboot), // 中注 · 将公开名 reboot 绑定到 Reboot
            make_protocol_function("set_enable", *this, &DummyRobot::SetEnable, "enable"), // 中注 · 将公开名 set_enable 绑定到 SetEnable
            make_protocol_function("set_rgb_enable", *this, &DummyRobot::SetRGBEnable, "enable"), // 中注 · 将公开名 set_rgb_enable 绑定到 SetRGBEnable
            make_protocol_function("set_rgb_mode", *this, &DummyRobot::SetRGBMode, "mode"), // 中注 · 将公开名 set_rgb_mode 绑定到 SetRGBMode
            make_protocol_function("move_j", *this, &DummyRobot::MoveJ, "j1", "j2", "j3", "j4", "j5", "j6"), // 中注 · 将公开名 move_j 绑定到 MoveJ
            make_protocol_function("move_l", *this, &DummyRobot::MoveL, "x", "y", "z", "a", "b", "c"), // 中注 · 将公开名 move_l 绑定到 MoveL
            make_protocol_function("set_joint_speed", *this, &DummyRobot::SetJointSpeed, "speed"), // 中注 · 将公开名 set_joint_speed 绑定到 SetJointSpeed
            make_protocol_function("set_joint_acc", *this, &DummyRobot::SetJointAcceleration, "acc"), // 中注 · 将公开名 set_joint_acc 绑定到 SetJointAcceleration
            make_protocol_function("set_command_mode", *this, &DummyRobot::SetCommandMode, "mode"), // 中注 · 将公开名 set_command_mode 绑定到 SetCommandMode
            make_protocol_object("tuning", tuningHelper.MakeProtocolDefinitions()) // 中注 · 挂接子对象 tuning 的可访问接口
        );                                      // 中注 · 结束协议成员列表的构造并返回
    }                                           // 中注 · 结束第 150 行开启的代码块


    class CommandHandler                        // 中注 · 将文本命令的接收与执行分开
    {                                           // 中注 · 开始第 177 行的代码块
    public:                                     // 中注 · 后续成员可从类的外部使用
        explicit CommandHandler(DummyRobot* _context) : context(_context) // 中注 · 保存机械臂实例，供解析时调用
        {                                       // 中注 · 开始第 180 行的代码块
            commandFifo = osMessageQueueNew(16, 64, nullptr); // 中注 · 创建最多容纳 16 项的队列，每项固定 64 字节
        }                                       // 中注 · 结束第 181 行开启的代码块

        uint32_t Push(const std::string &_cmd); // 中注 · 尝试将命令加入队尾
        std::string Pop(uint32_t timeout);      // 中注 · 带超时地取出队头文本
        uint32_t ParseCommand(const std::string &_cmd); // 中注 · 依据模式解析命令并调用规划函数
        uint32_t GetSpace();                    // 中注 · 查询剩余槽位
        void ClearFifo();                       // 中注 · 丢弃待处理命令
        void EmergencyStop();                   // 中注 · 软件停止并清队列，没有直接切断动力


    private:                                    // 中注 · 后续成员仅供类自身及其友元访问
        DummyRobot* context;                    // 中注 · 指向命令要作用的机械臂
        osMessageQueueId_t commandFifo;         // 中注 · 保存实时系统返回的队列句柄
        char strBuffer[64]{};                   // 中注 · 用于接收一条固定长度的消息
    };                                          // 中注 · 结束第 178 行开启的定义或初始化
    CommandHandler commandHandler = CommandHandler(this); // 中注 · 为当前对象构造命令处理器


private:                                        // 中注 · 后续成员仅供类自身及其友元访问
    CAN_HandleTypeDef* hcan;                    // 中注 · 保存主 CAN 总线指针
    float jointSpeed = DEFAULT_JOINT_SPEED;     // 中注 · 缓存实际用于规划的速度值
    float jointSpeedRatio = 1;                  // 中注 · 保存模式倍率，初始为 1
    DOF6Kinematic::Joint6D_t dynamicJointSpeeds = {0.5f, 0.5f, 0.5f, 1.5f, 1.5f, 1.5f}; // 中注 · BIN 0x1163A～0x1165E。前三轴速度参数初始为 0.5，后三轴为 1.5，MoveJ 接受新目标后会覆盖。
    DOF6Kinematic* dof6Solver;                  // 中注 · 持有六轴运动学求解器
    bool isEnabled = false;                     // 中注 · 初始软件使能标志为假
    bool isRGBEnabled = true;                        // 中注 · BIN 0x1163E、0x11662。小端半字 0x0100 同时初始化相邻两个布尔量，软件使能为假，灯效开关为真。
    uint32_t rgbMode = 0;                       // 中注 · 默认灯效编号为 0
};                                              // 中注 · 结束第 57 行开启的定义或初始化


#endif //REF_STM32F4_FW_DUMMY_ROBOT_H           // 中注 · 结束从第 1 行开始的条件编译
