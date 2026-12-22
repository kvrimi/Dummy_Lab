
#include "common_inc.h"                         // 中注 · 引入工程共享的外设声明与应用类

/*----------------- 1.Add Your Extern Variables Here (Optional) ------------------*/ // 中注 · 外部对象声明区
extern DummyRobot dummy;                        // 中注 · 引用已经存在的全局机械臂
#define TEST_ADC_CHANNEL_0 0                    // 中注 · 给示例电压查询指定 ADC 通道编号 0
class HelperFunctions                           // 中注 · 把板级查询封装成可供 Fibre 注册的成员函数
{                                               // 中注 · 开始第 7 行的代码块
public:                                         // 中注 · 后续成员可从类的外部使用
    /*--------------- 2.Add Your Helper Functions Helper Here (optional) ----------------*/ // 中注 · 这里可以定义更多板级接口
    float GetTemperatureHelper()                // 中注 · 读取主控芯片温度，与电机温度接口分开
    {                                           // 中注 · 开始第 11 行的代码块
        return AdcGetChipTemperature();         // 中注 · 直接返回 ADC 层计算的芯片温度
    }                                           // 中注 · 结束第 12 行开启的代码块

    /*just AN test for how to add a new CLI command through fibre protocol*/ // 中注 · 作者用读电压演示新增 Fibre 函数
    float GetVoltageHelper()                    // 中注 · 定义返回浮点电压的函数
    {                                           // 中注 · 开始第 17 行的代码块
        return AdcGetVoltage(TEST_ADC_CHANNEL_0); // 中注 · 读取前面指定的模拟通道
    }                                           // 中注 · 结束第 18 行开启的代码块


} staticFunctions;                              // 中注 · 结束类声明，同时定义供协议绑定的实例


// Define options that intractable with "reftool". // 中注 · 这里描述工具可访问的对象和函数
static inline auto MakeObjTree()                // 中注 · 构造 Fibre 协议树，返回类型由编译器推导
{                                               // 中注 · 开始第 27 行的代码块
    /*--------------- 3.Add Your Protocol Variables & Functions Here ----------------*/ // 中注 · 在下面的列表中添加成员
    return make_protocol_member_list(           // 中注 · 返回可公开访问的成员列表
        // Add Read-Only Variables              // 中注 · 先注册只读属性
        make_protocol_ro_property("serial_number", &serialNumber), // 中注 · 将主控序列号的地址绑定为只读属性
        make_protocol_function("get_temperature", staticFunctions, &HelperFunctions::GetTemperatureHelper), // 中注 · 将温度接口绑定到辅助对象的方法
        make_protocol_function("get_voltage", staticFunctions, &HelperFunctions::GetVoltageHelper), // 中注 · 将电压接口绑定到辅助对象的方法
        make_protocol_object("robot", dummy.MakeProtocolDefinitions()) // 中注 · 将 dummy 的所有协议项挂入 robot 子树
    );                                          // 中注 · 结束根对象的成员列表
}                                               // 中注 · 结束第 28 行开启的代码块


COMMIT_PROTOCOL                                 // 中注 · 展开通信层宏生成协议对象的发布逻辑，和 ASCII 文本命令是两套入口
