#include "ctrl_step.hpp"                        // 中注 · 引入步进驱动类及成员函数声明
#include "communication.hpp"                    // 中注 · 引入通信接口、发送函数和数据流


CtrlStepMotor::CtrlStepMotor(CAN_HandleTypeDef* _hcan, uint8_t _id, bool _inverse, // 中注 · 构造驱动代理，传入总线、节点号和方向开关
                             uint8_t _reduction, float _angleLimitMin, float _angleLimitMax) : // 中注 · 补齐减速比和关节角上下限
    nodeID(_id), hcan(_hcan), inverseDirection(_inverse), reduction(_reduction), // 中注 · 保存通信及传动参数，方向用于收发两侧换算
    angleLimitMin(_angleLimitMin), angleLimitMax(_angleLimitMax) // 中注 · 保存上下限，由上层 MoveJ 使用
{                                               // 中注 · 开始第 8 行的代码块
    txHeader =                                  // 中注 · 开始设置该对象共用的 CAN 帧头
        {                                       // 中注 · 开始第 10 行的代码块
            .StdId = 0,                         // 中注 · 标准标识符先置零，发送前按节点和命令填写
            .ExtId = 0,                         // 中注 · 扩展标识符清零，本帧不使用它
            .IDE = CAN_ID_STD,                  // 中注 · 选择 11 位标准标识符
            .RTR = CAN_RTR_DATA,                // 中注 · 选择携带数据的帧类型
            .DLC = 8,                           // 中注 · 规定载荷长 8 字节，未改写的字节会沿用缓冲区内容
            .TransmitGlobalTime = DISABLE       // 中注 · 关闭控制器附加全局时间的选项
        };                                      // 中注 · 结束第 11 行开启的定义或初始化
}                                               // 中注 · 结束第 9 行开启的代码块


void CtrlStepMotor::SetEnable(bool _enable)     // 中注 · 封装操作，请求驱动使能或失能
{                                               // 中注 · 开始第 22 行的代码块
    state = _enable ? FINISH : STOP;            // 中注 · 依据请求直接设置本地状态，没有等待电机确认

    uint8_t mode = 0x01;                        // 中注 · 0x01 对应的操作是请求驱动使能或失能
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Int to Bytes                             // 中注 · 下面把整数的内存表示拆成四个字节
    uint32_t val = _enable ? 1 : 0;             // 中注 · 将布尔量编码为 32 位整数，开为 1、关为 0
    auto* b = (unsigned char*) &val;            // 中注 · 用无符号字节指针读取 val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，请求驱动使能或失能
}                                               // 中注 · 结束第 23 行开启的代码块

void CtrlStepMotor::SetEnableTemp(bool _enable) // 中注 · 封装操作，设置温度功能的开关
{                                               // 中注 · 开始第 38 行的代码块
    uint8_t mode = 0x7d;                        // 中注 · 0x7d 对应的操作是设置温度功能的开关
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Int to Bytes                             // 中注 · 下面把整数的内存表示拆成四个字节
    uint32_t val = _enable ? 1 : 0;             // 中注 · 将布尔量编码为 32 位整数，开为 1、关为 0
    auto* b = (unsigned char*) &val;            // 中注 · 用无符号字节指针读取 val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置温度功能的开关
}                                               // 中注 · 结束第 39 行开启的代码块

void CtrlStepMotor::DoCalibration()             // 中注 · 封装操作，请求驱动执行校准
{                                               // 中注 · 开始第 52 行的代码块
    uint8_t mode = 0x02;                        // 中注 · 0x02 对应的操作是请求驱动执行校准
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，请求驱动执行校准
}                                               // 中注 · 结束第 53 行开启的代码块


void CtrlStepMotor::SetCurrentSetPoint(float _val) // 中注 · 封装操作，设置电流目标
{                                               // 中注 · 开始第 61 行的代码块
    state = RUNNING;                            // 中注 · 先把本地状态标为运行

    uint8_t mode = 0x03;                        // 中注 · 0x03 对应的操作是设置电流目标
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置电流目标
}                                               // 中注 · 结束第 62 行开启的代码块


void CtrlStepMotor::SetVelocitySetPoint(float _val) // 中注 · 封装操作，设置速度目标
{                                               // 中注 · 开始第 77 行的代码块
    state = RUNNING;                            // 中注 · 发速度命令前先标为运行

    uint8_t mode = 0x04;                        // 中注 · 0x04 对应的操作是设置速度目标
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置速度目标
}                                               // 中注 · 结束第 78 行开启的代码块


void CtrlStepMotor::SetPositionSetPoint(float _val) // 中注 · 封装操作，按电机圈数设置位置目标
{                                               // 中注 · 开始第 93 行的代码块
    uint8_t mode = 0x05;                        // 中注 · 0x05 对应的操作是按电机圈数设置位置目标
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need ACK                  // 中注 · 这个位置命令将第 5 字节置 1，按协议请求反馈

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，按电机圈数设置位置目标
}                                               // 中注 · 结束第 94 行开启的代码块


void CtrlStepMotor::SetPositionWithVelocityLimit(float _pos, float _vel) // 中注 · 封装操作，发送电机目标圈数与速度上限
{                                               // 中注 · 开始第 108 行的代码块
    uint8_t mode = 0x07;                        // 中注 · 0x07 对应的操作是发送电机目标圈数与速度上限
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_pos;           // 中注 · 用无符号字节指针读取 _pos 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    b = (unsigned char*) &_vel;                 // 中注 · 换成速度浮点值的首字节地址
    for (int i = 4; i < 8; i++)                 // 中注 · 遍历帧中第 5～8 字节
        canBuf[i] = *(b + i - 4);               // 中注 · 把速度的四个字节写入后半帧，前半帧是位置

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，发送电机目标圈数与速度上限
}                                               // 中注 · 结束第 109 行开启的代码块


void CtrlStepMotor::SetNodeID(uint32_t _id)     // 中注 · 封装操作，请求更改节点地址
{                                               // 中注 · 开始第 125 行的代码块
    uint8_t mode = 0x11;                        // 中注 · 0x11 对应的操作是请求更改节点地址
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Int to Bytes                             // 中注 · 下面把整数的内存表示拆成四个字节
    auto* b = (unsigned char*) &_id;            // 中注 · 用无符号字节指针读取 _id 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，请求更改节点地址
}                                               // 中注 · 结束第 126 行开启的代码块


void CtrlStepMotor::SetCurrentLimit(float _val) // 中注 · 封装操作，设置驱动电流上限
{                                               // 中注 · 开始第 140 行的代码块
    uint8_t mode = 0x12;                        // 中注 · 0x12 对应的操作是设置驱动电流上限
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置驱动电流上限
}                                               // 中注 · 结束第 141 行开启的代码块


void CtrlStepMotor::SetVelocityLimit(float _val) // 中注 · 封装操作，设置速度上限
{                                               // 中注 · 开始第 155 行的代码块
    uint8_t mode = 0x13;                        // 中注 · 0x13 对应的操作是设置速度上限
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置速度上限
}                                               // 中注 · 结束第 156 行开启的代码块


void CtrlStepMotor::SetAcceleration(float _val) // 中注 · 封装操作，设置驱动加速度
{                                               // 中注 · 开始第 170 行的代码块
    uint8_t mode = 0x14;                        // 中注 · 0x14 对应的操作是设置驱动加速度
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Float to Bytes                           // 中注 · 下面按内存表示复制浮点数，并不进行数值取整
    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 0; // Need save to EEPROM or not // 中注 · 第 5 字节置 0，本次参数不请求持久化

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置驱动加速度
}                                               // 中注 · 结束第 171 行开启的代码块


void CtrlStepMotor::ApplyPositionAsHome()       // 中注 · 封装操作，请求把当前位置作为零点
{                                               // 中注 · 开始第 185 行的代码块
    uint8_t mode = 0x15;                        // 中注 · 0x15 对应的操作是请求把当前位置作为零点
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，请求把当前位置作为零点
}                                               // 中注 · 结束第 186 行开启的代码块


void CtrlStepMotor::SetEnableOnBoot(bool _enable) // 中注 · 封装操作，配置上电时是否自动使能
{                                               // 中注 · 开始第 194 行的代码块
    uint8_t mode = 0x16;                        // 中注 · 0x16 对应的操作是配置上电时是否自动使能
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    // Int to Bytes                             // 中注 · 下面把整数的内存表示拆成四个字节
    uint32_t val = _enable ? 1 : 0;             // 中注 · 将布尔量编码为 32 位整数，开为 1、关为 0
    auto* b = (unsigned char*) &val;            // 中注 · 用无符号字节指针读取 val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，配置上电时是否自动使能
}                                               // 中注 · 结束第 195 行开启的代码块


void CtrlStepMotor::SetEnableStallProtect(bool _enable) // 中注 · 封装操作，配置堵转保护开关
{                                               // 中注 · 开始第 210 行的代码块
    uint8_t mode = 0x1B;                        // 中注 · 0x1B 对应的操作是配置堵转保护开关
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    uint32_t val = _enable ? 1 : 0;             // 中注 · 将布尔量编码为 32 位整数，开为 1、关为 0
    auto* b = (unsigned char*) &val;            // 中注 · 用无符号字节指针读取 val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，配置堵转保护开关
}                                               // 中注 · 结束第 211 行开启的代码块


void CtrlStepMotor::Reboot()                    // 中注 · 封装操作，请求驱动重启
{                                               // 中注 · 开始第 225 行的代码块
    uint8_t mode = 0x7f;                        // 中注 · 0x7f 对应的操作是请求驱动重启
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，请求驱动重启
}                                               // 中注 · 结束第 226 行开启的代码块

uint32_t CtrlStepMotor::GetTemp()               // 中注 · 封装操作，请求温度并返回当前缓存
{                                               // 中注 · 开始第 233 行的代码块
    uint8_t mode = 0x25;                        // 中注 · 0x25 对应的操作是请求温度并返回当前缓存
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，请求温度并返回当前缓存
    return temperature;                         // 中注 · 立即返回缓存，刚发出的查询可能尚未收到回复
}                                               // 中注 · 结束第 234 行开启的代码块

void CtrlStepMotor::EraseConfigs()              // 中注 · 封装操作，请求驱动擦除配置
{                                               // 中注 · 开始第 242 行的代码块
    uint8_t mode = 0x7e;                        // 中注 · 0x7e 对应的操作是请求驱动擦除配置
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，请求驱动擦除配置
}                                               // 中注 · 结束第 243 行开启的代码块


void CtrlStepMotor::SetAngle(float _angle)      // 中注 · 封装操作，按相对关节角设位置
{                                               // 中注 · 开始第 251 行的代码块
    _angle = inverseDirection ? -_angle : _angle; // 中注 · 反向轴取相反数，正向轴保持原角度
    float stepMotorCnt = _angle / 360.0f * (float) reduction; // 中注 · 相对关节角除以 360 得到关节圈数，再乘减速比得到电机圈数
    SetPositionSetPoint(stepMotorCnt);          // 中注 · 把电机圈数交给位置命令封装
}                                               // 中注 · 结束第 252 行开启的代码块


void CtrlStepMotor::SetAngleWithVelocityLimit(float _angle, float _vel) // 中注 · 封装操作，按相对关节角和限速设位置
{                                               // 中注 · 开始第 259 行的代码块
    _angle = inverseDirection ? -_angle : _angle; // 中注 · 按本轴方向开关换算相对关节角，速度上限不改符号
    float stepMotorCnt = _angle / 360.0f * (float) reduction; // 中注 · 将关节转角换算为电机圈数。例如 J3 相对角 7.2° 乘 50 再除以 360° 得 1 圈。
    SetPositionWithVelocityLimit(stepMotorCnt, _vel); // 中注 · 下发电机圈数和速度上限这两个浮点数
}                                               // 中注 · 结束第 260 行开启的代码块


void CtrlStepMotor::UpdateAngle()               // 中注 · 封装操作，向驱动请求位置反馈
{                                               // 中注 · 开始第 267 行的代码块
    uint8_t mode = 0x23;                        // 中注 · 0x23 对应的操作是向驱动请求位置反馈
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，向驱动请求位置反馈
}                                               // 中注 · 结束第 268 行开启的代码块


void CtrlStepMotor::UpdateAngleCallback(float _pos, bool _isFinished) // 中注 · 封装操作，处理驱动返回的圈数和完成标志
{                                               // 中注 · 开始第 276 行的代码块
    state = _isFinished ? FINISH : RUNNING;     // 中注 · 将收到的布尔完成位转成本地 FINISH 或 RUNNING 状态

    float tmp = _pos / (float) reduction * 360; // 中注 · 电机圈数除以减速比还原关节圈数，再乘 360 转成度
    angle = inverseDirection ? -tmp : tmp;      // 中注 · 按方向标记恢复相对关节角，上层还会加回 initPose
}                                               // 中注 · 结束第 277 行开启的代码块


void CtrlStepMotor::SetDceKp(int32_t _val)      // 中注 · 封装操作，设置 DCE 比例系数 Kp
{                                               // 中注 · 开始第 285 行的代码块
    uint8_t mode = 0x17;                        // 中注 · 0x17 对应的操作是设置 DCE 比例系数 Kp
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置 DCE 比例系数 Kp
}                                               // 中注 · 结束第 286 行开启的代码块


void CtrlStepMotor::SetDceKv(int32_t _val)      // 中注 · 封装操作，设置 DCE 速度项系数 Kv
{                                               // 中注 · 开始第 299 行的代码块
    uint8_t mode = 0x18;                        // 中注 · 0x18 对应的操作是设置 DCE 速度项系数 Kv
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置 DCE 速度项系数 Kv
}                                               // 中注 · 结束第 300 行开启的代码块


void CtrlStepMotor::SetDceKi(int32_t _val)      // 中注 · 封装操作，设置 DCE 积分系数 Ki
{                                               // 中注 · 开始第 313 行的代码块
    uint8_t mode = 0x19;                        // 中注 · 0x19 对应的操作是设置 DCE 积分系数 Ki
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置 DCE 积分系数 Ki
}                                               // 中注 · 结束第 314 行开启的代码块


void CtrlStepMotor::SetDceKd(int32_t _val)      // 中注 · 封装操作，设置 DCE 微分系数 Kd
{                                               // 中注 · 开始第 327 行的代码块
    uint8_t mode = 0x1A;                        // 中注 · 0x1A 对应的操作是设置 DCE 微分系数 Kd
    txHeader.StdId = nodeID << 7 | mode;        // 中注 · 节点号左移七位，再并入低七位功能码

    auto* b = (unsigned char*) &_val;           // 中注 · 用无符号字节指针读取 _val 的原始数据
    for (int i = 0; i < 4; i++)                 // 中注 · 从低地址到高地址依次处理四个字节
        canBuf[i] = *(b + i);                   // 中注 · 把第 i 个字节复制到 CAN 帧前四字节中的对应位置
    canBuf[4] = 1; // Need save to EEPROM or not // 中注 · 第 5 字节置 1，请求驱动保存到非易失存储器

    CanSendMessage(get_can_ctx(hcan), canBuf, &txHeader); // 中注 · 用当前总线、载荷和帧头提交发送请求，设置 DCE 微分系数 Kd
}                                               // 中注 · 结束第 328 行开启的代码块
