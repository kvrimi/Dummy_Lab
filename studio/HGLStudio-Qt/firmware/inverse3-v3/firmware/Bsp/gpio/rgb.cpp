#include "rgb.hpp"                              // 中注 · 引入RGB 灯效类

RGB::RGB(uint8_t m) {                           // 中注 · 构造灯效对象，参数 m 在本实现没有被读取
    //init here                                 // 中注 · 这里预留初始化代码
}                                               // 中注 · 结束第 3 行开启的代码块

void RGB::Run(RGB::Rgb_style_t mode) {          // 中注 · 根据枚举值运行一帧灯效
    switch (mode) {                             // 中注 · 按调用者的选择分流
        case RAINBOW: {                         // 中注 · 彩虹模式
            RainBow();                          // 中注 · 按灯珠编号插值混色
            break;                              // 中注 · 退出模式选择
        }                                       // 中注 · 结束第 9 行开启的代码块
        case FADE:{                             // 中注 · 渐亮模式
            Fade();                             // 中注 · 更新灰度值
            break;                              // 中注 · 结束渐亮分支
        }                                       // 中注 · 结束第 13 行开启的代码块
        case BLINK:{                            // 中注 · 闪烁模式
            Blink();                            // 中注 · 按计数器切换亮暗
            break;                              // 中注 · 结束闪烁分支
        }                                       // 中注 · 结束第 17 行开启的代码块
        case ALLRed:{                           // 中注 · 红色模式
            PureColor(ALLRed);                  // 中注 · 请求所有灯珠显示红色
            break;                              // 中注 · 退出选择
        }                                       // 中注 · 结束第 21 行开启的代码块
        case ALLGreen:{                         // 中注 · 绿色模式
            PureColor(ALLGreen);                // 中注 · 请求所有灯珠显示绿色
            break;                              // 中注 · 退出选择
        }                                       // 中注 · 结束第 25 行开启的代码块
        case ALLBlue:{                          // 中注 · 蓝色模式
            PureColor(ALLBlue);                 // 中注 · 请求所有灯珠显示蓝色
            break;                              // 中注 · 退出选择
        }                                       // 中注 · 结束第 29 行开启的代码块
        default:                                // 中注 · 其他模式含 ALLOff 都到这里
            break;                              // 中注 · 这里直接退出，未发送熄灯数据
    }                                           // 中注 · 结束第 8 行开启的代码块
}                                               // 中注 · 结束第 7 行开启的代码块

void RGB::Interrupt(uint8_t flag) {             // 中注 · 供 PWM 发送完成回调通知本对象
    data_sentflag = flag;                       // 中注 · 修改标志，让等待发送的逻辑可以继续
}                                               // 中注 · 结束第 38 行开启的代码块


