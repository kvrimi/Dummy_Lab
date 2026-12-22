#ifndef REF_STM32F4_COMMON_INC_H                // 中注 · 检查本头文件的保护宏，防止被重复展开
#define REF_STM32F4_COMMON_INC_H                // 中注 · 定义头文件保护宏，同一编译单元再次包含时将跳过正文

#define CONFIG_FW_VERSION 1.0                   // 中注 · 编译期版本宏 1.0，不能据此判断具体 BIN 版本

/*---------------------------- C Scope ---------------------------*/ // 中注 · 下面是 C 和 C++ 都会使用的接口
#ifdef __cplusplus                              // 中注 · 仅当使用 C++ 编译器时处理下面的内容
extern "C" {                                    // 中注 · 后续声明使用 C 链接名，便于 C 与 C++ 互相调用
#endif                                          // 中注 · 结束从第 7 行开始的条件编译


#include "FreeRTOS.h"                           // 中注 · 引入实时操作系统的基础类型和配置
#include "task.h"                               // 中注 · 引入任务通知等调度接口
#include "main.h"                               // 中注 · 引入底层启动代码和板级定义
#include "cmsis_os.h"                           // 中注 · 引入CMSIS 实时系统接口
#include "freertos_inc.h"                       // 中注 · 引入本工程的任务句柄和信号量声明
#include "adc.h"                                // 中注 · 引入模数转换器的声明
#include "tim.h"                                // 中注 · 引入定时器外设句柄
#include "time_utils.h"                         // 中注 · 引入微秒计时等工具

void Main(void);                                // 中注 · 声明大写 Main，让底层启动代码能调用应用入口

extern uint64_t serialNumber;                   // 中注 · 引用其他文件定义的 64 位序列号
extern char serialNumberStr[13];                // 中注 · 为序列号文本预留 13 个字符位置
//extern uint64_t myserial;                     // 中注 · 旧声明被注释，编译器会忽略

#ifdef __cplusplus                              // 中注 · 仅当使用 C++ 编译器时处理下面的内容
}                                               // 中注 · 结束第 8 行开启的代码块

/*---------------------------- C++ Scope ---------------------------*/ // 中注 · 下面的类和模板只在 C++ 编译时引入
#include "communication.hpp"                    // 中注 · 引入通信接口、发送函数和数据流
#include "eeprom_interface.h"                   // 中注 · 引入非易失参数存储接口
#include "U8g2lib.hpp"                          // 中注 · 引入OLED 图形绘制库
#include "MPU6050.hpp"                          // 中注 · 引入惯性传感器驱动
#include "encoder.hpp"                          // 中注 · 引入编码器输入封装
#include "analog.hpp"                           // 中注 · 引入电压、温度等模拟量读数
#include "pwm.hpp"                              // 中注 · 引入脉宽调制输出封装
#include "rgb.hpp"                              // 中注 · 引入RGB 灯效类
#include "timer.hpp"                            // 中注 · 引入用户定时器和回调封装
#include "actuators/mintasca/sca.hpp"           // 中注 · 引入另一类执行器的接口，本文件仅引入声明
#include "actuators/ctrl_step/ctrl_step.hpp"    // 中注 · 引入CAN 步进驱动的封装
#include "instances/dummy_robot.h"              // 中注 · 引入整机控制类及其依赖


#endif                                          // 中注 · 结束从第 27 行开始的条件编译
#endif //REF_STM32F4_COMMON_INC_H               // 中注 · 结束从第 1 行开始的条件编译
