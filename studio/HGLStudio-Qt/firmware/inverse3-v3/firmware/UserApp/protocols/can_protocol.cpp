#include "common_inc.h"                         // 中注 · 引入工程共享的外设声明与应用类


// Used for response CAN message.               // 中注 · 作者为回应帧准备了下方的发送头
static CAN_TxHeaderTypeDef txHeader =           // 中注 · 定义本文件静态发送头，本接收函数没有用它回传
    {                                           // 中注 · 开始第 5 行的代码块
        .StdId = 0,                             // 中注 · 标准标识符先置零，发送前按节点和命令填写
        .ExtId = 0,                             // 中注 · 扩展标识符清零，本帧不使用它
        .IDE = CAN_ID_STD,                      // 中注 · 选择 11 位标准标识符
        .RTR = CAN_RTR_DATA,                    // 中注 · 选择携带数据的帧类型
        .DLC = 8,                               // 中注 · 规定载荷长 8 字节，未改写的字节会沿用缓冲区内容
        .TransmitGlobalTime = DISABLE           // 中注 · 关闭控制器附加全局时间的选项
    };                                          // 中注 · 结束第 6 行开启的定义或初始化

extern DummyRobot dummy;                        // 中注 · 复用主程序中的机械臂对象

void OnCanMessage(CAN_context* canCtx, CAN_RxHeaderTypeDef* rxHeader, uint8_t* data) // 中注 · 接收总线上下文、接收帧头和原始载荷指针
{                                               // 中注 · 开始第 17 行的代码块
    // Common CAN message callback, uses ID 32~0x7FF. // 中注 · 作者约定该回调处理指定范围的 CAN 消息
    if (canCtx->handle->Instance == CAN1)       // 中注 · 按控制器实例分流，关节反馈走 CAN1
    {                                           // 中注 · 开始第 20 行的代码块
        uint8_t id = rxHeader->StdId >> 7; // 4Bits ID & 7Bits Msg // 中注 · 标准帧 ID 右移 7 位取得高 4 位节点号，这里没有检查电机数组边界
        uint8_t cmd = rxHeader->StdId & 0x7F; // 4Bits ID & 7Bits Msg // 中注 · 用掩码保留低 7 位命令号

        /*----------------------- ↓ Add Your CAN1 Packet Protocol Here ↓ ------------------------*/ // 中注 · CAN1 自定义解析开始
        switch (cmd)                            // 中注 · 按命令号区分位置和温度等反馈
        {                                       // 中注 · 开始第 26 行的代码块
            case 0x23:                          // 中注 · 位置反馈帧
                dummy.motorJ[id]->UpdateAngleCallback(*(float*) (data), data[4]); // 中注 · 将前四个字节解释为浮点圈数，第五字节转成完成标志。此处未检查帧长或下标
                break;                          // 中注 · 位置分支结束
            case 0x25:                          // 中注 · 温度反馈帧
                 memcpy(&dummy.motorJ[id]->temperature, data, sizeof(uint32_t));//(uint32_t) (data); // 中注 · 前四字节原样复制为无符号温度缓存，此处不做单位换算
                break;                          // 中注 · 温度分支结束
            default:                            // 中注 · 其他命令进入默认分支
                break;                          // 中注 · 没有专门处理其载荷
        }                                       // 中注 · 结束第 27 行开启的代码块

        dummy.UpdateJointAnglesCallback();      // 中注 · 汇总六轴缓存并刷新完成位，即使刚才处理的是温度帧也会调用

    } else if (canCtx->handle->Instance == CAN2) // 中注 · 另一条总线的入口
    {                                           // 中注 · 开始第 40 行的代码块
        /*----------------------- ↓ Add Your CAN2 Packet Protocol Here ↓ ------------------------*/ // 中注 · CAN2 预留区，没有具体解析语句
    }                                           // 中注 · 结束第 41 行开启的代码块
    /*----------------------- ↑ Add Your Packet Protocol Here ↑ ------------------------*/ // 中注 · 结束预留区
}                                               // 中注 · 结束第 18 行开启的代码块