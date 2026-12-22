#ifndef DUMMY_CORE_FW_CTRL_STEP_HPP             // 中注 · 检查本头文件的保护宏，防止被重复展开
#define DUMMY_CORE_FW_CTRL_STEP_HPP             // 中注 · 定义头文件保护宏，同一编译单元再次包含时将跳过正文

#include "fibre/protocol.hpp"                   // 中注 · 引入Fibre 协议对象和函数注册模板
#include "can.h"                                // 中注 · 引入主控 CAN 外设类型和句柄

class CtrlStepMotor                             // 中注 · 每个对象代表一个 CAN 节点，0 号另作广播用
{                                               // 中注 · 开始第 7 行的代码块
public:                                         // 中注 · 后续成员可从类的外部使用
    enum State                                  // 中注 · 定义主控缓存的驱动状态
    {                                           // 中注 · 开始第 10 行的代码块
        RUNNING,                                // 中注 · 当前标记为运行中
        FINISH,                                 // 中注 · 当前标记为已完成
        STOP                                    // 中注 · 当前标记为停止
    };                                          // 中注 · 结束第 11 行开启的定义或初始化


    const uint32_t CTRL_CIRCLE_COUNT = 200 * 256; // 中注 · 每圈按 200 整步、每步 256 细分计 51200，位置封包实际用浮点圈数

    CtrlStepMotor(CAN_HandleTypeDef* _hcan, uint8_t _id, bool _inverse = false, uint8_t _reduction = 1, // 中注 · 构造时传总线和地址，默认不反向且减速比为 1
                  float _angleLimitMin = -180, float _angleLimitMax = 180); // 中注 · 默认角度边界是正负 180 度，各轴可覆盖

    uint8_t nodeID;                             // 中注 · 保存节点地址，位于 CAN 标识符高 4 位
    float angle = 0;                            // 中注 · 缓存相对关节角，初始为零度
    float angleLimitMax;                        // 中注 · 保存本轴的机械角上限
    float angleLimitMin;                        // 中注 · 保存本轴的机械角下限
    uint32_t temperature = 0.0;                 // 中注 · 保存驱动温度返回的原始整数
    bool inverseDirection;                      // 中注 · 方向翻转开关，收发都用它
    uint8_t reduction;                          // 中注 · 每转一圈关节所需的电机圈数
    State state = STOP;                         // 中注 · 刚创建时将软件状态设为停止

    void SetAngle(float _angle);                // 中注 · 声明接口，用于按相对关节角设位置
    void SetAngleWithVelocityLimit(float _angle, float _vel); // 中注 · 声明接口，用于按相对关节角和限速设位置
    // CAN Command                              // 中注 · 以下接口覆盖不同的 CAN 功能码
    void SetEnable(bool _enable);               // 中注 · 声明接口，用于请求驱动使能或失能
    void SetEnableTemp(bool _enable);           // 中注 · 声明接口，用于设置温度功能的开关
    void DoCalibration();                       // 中注 · 声明接口，用于请求驱动执行校准
    void SetCurrentSetPoint(float _val);        // 中注 · 声明接口，用于设置电流目标
    void SetVelocitySetPoint(float _val);       // 中注 · 声明接口，用于设置速度目标
    void SetPositionSetPoint(float _val);       // 中注 · 声明接口，用于按电机圈数设置位置目标
    void SetPositionWithVelocityLimit(float _pos, float _vel); // 中注 · 声明接口，用于发送电机目标圈数与速度上限
    void SetNodeID(uint32_t _id);               // 中注 · 声明接口，用于请求更改节点地址
    void SetCurrentLimit(float _val);           // 中注 · 声明接口，用于设置驱动电流上限
    void SetVelocityLimit(float _val);          // 中注 · 声明接口，用于设置速度上限
    void SetAcceleration(float _val);           // 中注 · 声明接口，用于设置驱动加速度
    void SetDceKp(int32_t _val);                // 中注 · 声明接口，用于设置 DCE 比例系数 Kp
    void SetDceKv(int32_t _val);                // 中注 · 声明接口，用于设置 DCE 速度项系数 Kv
    void SetDceKi(int32_t _val);                // 中注 · 声明接口，用于设置 DCE 积分系数 Ki
    void SetDceKd(int32_t _val);                // 中注 · 声明接口，用于设置 DCE 微分系数 Kd
    void ApplyPositionAsHome();                 // 中注 · 声明接口，用于请求把当前位置作为零点
    void SetEnableOnBoot(bool _enable);         // 中注 · 声明接口，用于配置上电时是否自动使能
    void SetEnableStallProtect(bool _enable);   // 中注 · 声明接口，用于配置堵转保护开关
    void Reboot();                              // 中注 · 声明接口，用于请求驱动重启
    uint32_t GetTemp();                         // 中注 · 声明接口，用于请求温度并返回当前缓存
    void EraseConfigs();                        // 中注 · 声明接口，用于请求驱动擦除配置

    void UpdateAngle();                         // 中注 · 声明接口，用于向驱动请求位置反馈
    void UpdateAngleCallback(float _pos, bool _isFinished); // 中注 · 声明接口，用于处理驱动返回的圈数和完成标志


    // Communication protocol definitions       // 中注 · 以下内容注册到 Fibre 对象树
    auto MakeProtocolDefinitions()              // 中注 · 生成当前对象的接口清单，注册时不会执行这些动作
    {                                           // 中注 · 开始第 62 行的代码块
        return make_protocol_member_list(       // 中注 · 将下面的函数、属性或子对象组合成一份协议清单
            make_protocol_ro_property("angle", &angle), // 中注 · 把相对角度缓存暴露为只读属性
            make_protocol_function("reboot", *this, &CtrlStepMotor::Reboot), // 中注 · 将公开名 reboot 绑定到 Reboot，用于请求驱动重启
            make_protocol_function("get_temperature", *this, &CtrlStepMotor::GetTemp), // 中注 · 将公开名 get_temperature 绑定到 GetTemp，用于请求温度并返回当前缓存
            make_protocol_function("set_enable_temperature", *this, &CtrlStepMotor::SetEnableTemp, "enable"), // 中注 · 将公开名 set_enable_temperature 绑定到 SetEnableTemp，用于设置温度功能的开关
            make_protocol_function("erase_configs", *this, &CtrlStepMotor::EraseConfigs), // 中注 · 将公开名 erase_configs 绑定到 EraseConfigs，用于请求驱动擦除配置
            make_protocol_function("set_enable", *this, &CtrlStepMotor::SetEnable, "enable"), // 中注 · 将公开名 set_enable 绑定到 SetEnable，用于请求驱动使能或失能
            make_protocol_function("set_position_with_time", *this, // 中注 · 注册名中写的是 time，需看下一行实际绑定
                                   &CtrlStepMotor::SetPositionWithVelocityLimit, "pos", "time"), // 中注 · 实际绑定限速位置接口，第二参数在实现中按速度处理
            make_protocol_function("set_position", *this, &CtrlStepMotor::SetPositionSetPoint, "pos"), // 中注 · 将公开名 set_position 绑定到 SetPositionSetPoint，用于按电机圈数设置位置目标
            make_protocol_function("set_velocity", *this, &CtrlStepMotor::SetVelocitySetPoint, "vel"), // 中注 · 将公开名 set_velocity 绑定到 SetVelocitySetPoint，用于设置速度目标
            make_protocol_function("set_velocity_limit", *this, &CtrlStepMotor::SetVelocityLimit, "vel"), // 中注 · 将公开名 set_velocity_limit 绑定到 SetVelocityLimit，用于设置速度上限
            make_protocol_function("set_current", *this, &CtrlStepMotor::SetCurrentSetPoint, "current"), // 中注 · 将公开名 set_current 绑定到 SetCurrentSetPoint，用于设置电流目标
            make_protocol_function("set_current_limit", *this, &CtrlStepMotor::SetCurrentLimit, "current"), // 中注 · 将公开名 set_current_limit 绑定到 SetCurrentLimit，用于设置驱动电流上限
            make_protocol_function("set_node_id", *this, &CtrlStepMotor::SetNodeID, "id"), // 中注 · 将公开名 set_node_id 绑定到 SetNodeID，用于请求更改节点地址
            make_protocol_function("set_acceleration", *this, &CtrlStepMotor::SetAcceleration, "acc"), // 中注 · 将公开名 set_acceleration 绑定到 SetAcceleration，用于设置驱动加速度
            make_protocol_function("apply_home_offset", *this, &CtrlStepMotor::ApplyPositionAsHome), // 中注 · 将公开名 apply_home_offset 绑定到 ApplyPositionAsHome，用于请求把当前位置作为零点
            make_protocol_function("do_calibration", *this, &CtrlStepMotor::DoCalibration), // 中注 · 将公开名 do_calibration 绑定到 DoCalibration，用于请求驱动执行校准
            make_protocol_function("set_enable_on_boot", *this, &CtrlStepMotor::SetEnableOnBoot, "enable"), // 中注 · 将公开名 set_enable_on_boot 绑定到 SetEnableOnBoot，用于配置上电时是否自动使能
            make_protocol_function("set_dce_kp", *this, &CtrlStepMotor::SetDceKp, "vel"), // 中注 · 将公开名 set_dce_kp 绑定到 SetDceKp，用于设置 DCE 比例系数 Kp
            make_protocol_function("set_dce_kv", *this, &CtrlStepMotor::SetDceKv, "vel"), // 中注 · 将公开名 set_dce_kv 绑定到 SetDceKv，用于设置 DCE 速度项系数 Kv
            make_protocol_function("set_dce_ki", *this, &CtrlStepMotor::SetDceKi, "vel"), // 中注 · 将公开名 set_dce_ki 绑定到 SetDceKi，用于设置 DCE 积分系数 Ki
            make_protocol_function("set_dce_kd", *this, &CtrlStepMotor::SetDceKd, "vel"), // 中注 · 将公开名 set_dce_kd 绑定到 SetDceKd，用于设置 DCE 微分系数 Kd
            make_protocol_function("set_enable_stall_protect", *this, &CtrlStepMotor::SetEnableStallProtect, // 中注 · 将公开名 set_enable_stall_protect 绑定到 SetEnableStallProtect，用于配置堵转保护开关
                                   "enable"),   // 中注 · 补充这个保护开关参数的对外名称
            make_protocol_function("update_angle", *this, &CtrlStepMotor::UpdateAngle) // 中注 · 将公开名 update_angle 绑定到 UpdateAngle，用于向驱动请求位置反馈
        );                                      // 中注 · 结束协议成员列表的构造并返回
    }                                           // 中注 · 结束第 63 行开启的代码块


private:                                        // 中注 · 后续成员仅供类自身及其友元访问
    CAN_HandleTypeDef* hcan;                    // 中注 · 指向 CAN 硬件句柄
    uint8_t canBuf[8] = {};                     // 中注 · 分配八字节共用载荷，首次初始化为零，后续复用
    CAN_TxHeaderTypeDef txHeader = {};          // 中注 · 保存发送帧头，并零初始化
};                                              // 中注 · 结束第 8 行开启的定义或初始化

#endif //DUMMY_CORE_FW_CTRL_STEP_HPP            // 中注 · 结束从第 1 行开始的条件编译
