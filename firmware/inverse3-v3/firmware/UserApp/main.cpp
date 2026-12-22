#include "common_inc.h"                         // 中注 · 引入工程共享的外设声明与应用类


// On-board Screen, can choose from hi2c2 or hi2c0(soft i2c) // 中注 · 屏幕总线可选硬件 I²C 或软件模拟 I²C
SSD1306 oled(&hi2c0);                           // 中注 · 本工程选择软件总线 hi2c0 连接 OLED
// On-board Sensor, used hi2c1                  // 中注 · 惯性传感器使用另一条总线
MPU6050 mpu6050(&hi2c1);                        // 中注 · 创建 MPU6050 对象并绑定硬件 I²C1
// 5 User-Timers, can choose from htim7/htim10/htim11/htim13/htim14 // 中注 · 作者列出可供用户选择的五个定时器
Timer timerCtrlLoop(&htim7, 200);               // 中注 · 请求 TIM7 以 200 Hz 触发控制，名义间隔 5 ms
// 2x2-channel PWMs, used htim9 & htim12, each has 2-channel outputs // 中注 · 两组定时器分别提供两路 PWM 输出
PWM pwm(21000, 21000);                          // 中注 · 创建两组 PWM 并传入两个 21000 的配置值

RGB rgb(0);                                     // 中注 · 创建 RGB 灯控制对象，构造参数为 0
// Robot instance                               // 中注 · 下面创建全局机械臂对象
DummyRobot dummy(&hcan1);                       // 中注 · 绑定 CAN1，构造时建立六轴、夹爪和运动学对象


/* Thread Definitions -----------------------------------------------------*/ // 中注 · 以下定义实时系统的任务和句柄
osThreadId_t controlLoopFixUpdateHandle;        // 中注 · 保存周期任务的句柄，供定时器中断唤醒
void ThreadControlLoopFixUpdate(void* argument) // 中注 · 周期控制任务入口，argument 为系统传入的参数
{                                               // 中注 · 开始第 20 行的代码块
    for (;;)                                    // 中注 · 任务常驻，循环等待定时信号
    {                                           // 中注 · 开始第 22 行的代码块
        // Suspended here until got Notification. // 中注 · 任务在这里挂起，等待 TIM7 通知
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY); // 中注 · 无限期等任务通知。pdTRUE 表示取到后清空累计计数

        if (dummy.IsEnabled())                  // 中注 · 检查主控软件的使能标志
        {                                       // 中注 · 开始第 27 行的代码块
            // Send control command to Motors & update Joint states // 中注 · 使能时按模式输出命令并更新显示所需的状态
            switch (dummy.commandMode)          // 中注 · 读取当前命令模式
            {                                   // 中注 · 开始第 30 行的代码块
                case DummyRobot::COMMAND_TARGET_POINT_SEQUENTIAL: // 中注 · 顺序点位模式沿用下方公共逻辑
                case DummyRobot::COMMAND_TARGET_POINT_INTERRUPTABLE: // 中注 · 可打断模式也走同一条路径
                case DummyRobot::COMMAND_CONTINUES_TRAJECTORY: // 中注 · 连续轨迹同样周期性发送目标
                    dummy.MoveJoints(dummy.targetJoints); // 中注 · 将缓存的目标角和各轴速度逐轴发往 CAN
                    dummy.UpdateJointPose6D();  // 中注 · 用反馈角度计算当前末端位置和姿态
                    break;                      // 中注 · 本周期完成，离开模式选择
                case DummyRobot::COMMAND_MOTOR_TUNING: // 中注 · 调参时改为正弦激励
                    dummy.tuningHelper.Tick(10); // 中注 · 按 10 ms 推进波形，与前面请求的 5 ms 周期有差异
                    dummy.UpdateJointPose6D();  // 中注 · 更新末端姿态供显示或查询
                    break;                      // 中注 · 结束调参分支
            }                                   // 中注 · 结束第 31 行开启的代码块
        } else                                  // 中注 · 当软件使能标志为假时
        {                                       // 中注 · 开始第 43 行的代码块
            // Just update Joint states         // 中注 · 这个分支只更新状态
            dummy.UpdateJointAngles();          // 中注 · 广播位置请求，回包由 CAN 回调异步处理
            dummy.UpdateJointPose6D();          // 中注 · 先用现有缓存做正解，可能仍是上一帧的角度
        }                                       // 中注 · 结束第 44 行开启的代码块
    }                                           // 中注 · 结束第 23 行开启的代码块
}                                               // 中注 · 结束第 21 行开启的代码块


osThreadId_t ControlLoopUpdateHandle;           // 中注 · 保存命令处理任务的句柄
void ThreadControlLoopUpdate(void* argument)    // 中注 · 单独的命令线程，避免文本解析阻塞周期任务
{                                               // 中注 · 开始第 54 行的代码块
    for (;;)                                    // 中注 · 持续消费消息队列
    {                                           // 中注 · 开始第 56 行的代码块
        dummy.commandHandler.ParseCommand(dummy.commandHandler.Pop(osWaitForever)); // 中注 · 阻塞取出一条字符串，拿到后交给 ParseCommand
    }                                           // 中注 · 结束第 57 行开启的代码块
}                                               // 中注 · 结束第 55 行开启的代码块


osThreadId_t oledTaskHandle;                    // 中注 · 保存显示线程句柄
void ThreadOledUpdate(void* argument)           // 中注 · 启动屏幕更新逻辑
{                                               // 中注 · 开始第 64 行的代码块
    uint32_t t = micros();                      // 中注 · 读微秒计数作为帧间隔的起点
    char buf[16];                               // 中注 · 为显示关节状态预留字符缓冲区
    char cmdModeNames[4][4] = {"SEQ", "INT", "TRJ", "TUN"}; // 中注 · 四种模式各占三个可见字符和一个结尾零

    for (;;)                                    // 中注 · 循环合成屏幕内容
    {                                           // 中注 · 开始第 70 行的代码块
        mpu6050.Update(true);                   // 中注 · 读取惯性传感器并请求更新其数据

        oled.clearBuffer();                     // 中注 · 清空内存中的画面，暂不刷新屏幕
        oled.setFont(u8g2_font_5x8_tr);         // 中注 · 选择 5×8 字体
        oled.setCursor(0, 10);                  // 中注 · 把文字光标放到左上区域
        oled.printf("IMU:%.3f/%.3f", mpu6050.data.ax, mpu6050.data.ay); // 中注 · 以三位小数显示 X、Y 加速度
        oled.setCursor(85, 10);                 // 中注 · 将光标移到右上区域
        oled.printf("| FPS:%lu", 1000000 / (micros() - t)); // 中注 · 用一秒的微秒数除以帧间隔估计帧率
        t = micros();                           // 中注 · 记录本次时间，供下一帧相减

        oled.drawBox(0, 15, 128, 3);            // 中注 · 绘制一条宽 128、高 3 像素的分隔条
        oled.setCursor(0, 30);                  // 中注 · 移动到关节角一行
        oled.printf(">%3d|%3d|%3d|%3d|%3d|%3d", // 中注 · 准备六个有分隔符的整数显示位
                    (int) roundf(dummy.currentJoints.a[0]), (int) roundf(dummy.currentJoints.a[1]), // 中注 · 四舍五入显示 J1 和 J2
                    (int) roundf(dummy.currentJoints.a[2]), (int) roundf(dummy.currentJoints.a[3]), // 中注 · 接着显示 J3 和 J4
                    (int) roundf(dummy.currentJoints.a[4]), (int) roundf(dummy.currentJoints.a[5])); // 中注 · 最后补上 J5 和 J6

        oled.drawBox(40, 35, 128, 24);          // 中注 · 在右侧画填充矩形，用作位姿反色背景
        oled.setFont(u8g2_font_6x12_tr);        // 中注 · 换为较大的数字字体
        oled.setDrawColor(0);                   // 中注 · 把后续文字画成背景色，得到反白效果
        oled.setCursor(42, 45);                 // 中注 · 定位到位置数据起点
        oled.printf("%4d|%4d|%4d", (int) roundf(dummy.currentPose6D.X), // 中注 · 开始打印第一行，先取 X 的整数毫米值
                    (int) roundf(dummy.currentPose6D.Y), (int) roundf(dummy.currentPose6D.Z)); // 中注 · 补齐 Y 和 Z 两个分量
        oled.setCursor(42, 56);                 // 中注 · 光标移动到姿态角一行
        oled.printf("%4d|%4d|%4d", (int) roundf(dummy.currentPose6D.A), // 中注 · 开始打印 A 角的整数度值
                    (int) roundf(dummy.currentPose6D.B), (int) roundf(dummy.currentPose6D.C)); // 中注 · 补齐 B、C 两个角
        oled.setDrawColor(1);                   // 中注 · 恢复正常前景色
        oled.setCursor(0, 45);                  // 中注 · 移动到位置标签处
        oled.printf("[XYZ]:");                  // 中注 · 标记这行是三个位置坐标
        oled.setCursor(0, 56);                  // 中注 · 移动到姿态标签处
        oled.printf("[ABC]:");                  // 中注 · 标记这行是三个欧拉角

        oled.setFont(u8g2_font_10x20_tr);       // 中注 · 选择底部状态栏使用的大字体
        oled.setCursor(0, 78);                  // 中注 · 把光标移到底部
        if (dummy.IsEnabled())                  // 中注 · 根据主控使能标志决定状态栏内容
        {                                       // 中注 · 开始第 106 行的代码块
            for (int i = 1; i <= 6; i++)        // 中注 · 枚举 J1～J6
                buf[i - 1] = (dummy.jointsStateFlag & (1 << i) ? '*' : '_'); // 中注 · 完成位为 1 显示星号，否则显示下划线
            buf[6] = 0;                         // 中注 · 在第六个字符后写入字符串结束符
            oled.printf("[%s] %s", cmdModeNames[dummy.commandMode - 1], buf); // 中注 · 模式编号从 1 开始，减一后取缩写并打印六轴状态
        } else                                  // 中注 · 软件未使能时
        {                                       // 中注 · 开始第 112 行的代码块
            oled.printf("[%s] %s", cmdModeNames[dummy.commandMode - 1], "======"); // 中注 · 打印模式缩写和六个等号作为占位
        }                                       // 中注 · 结束第 113 行开启的代码块

        oled.sendBuffer();                      // 中注 · 一次把画面缓冲区传给 OLED
    }                                           // 中注 · 结束第 71 行开启的代码块
}                                               // 中注 · 结束第 65 行开启的代码块


/* Timer Callbacks -------------------------------------------------------*/ // 中注 · 以下是定时器的中断回调
void OnTimer7Callback()                         // 中注 · TIM7 到期后执行，负责唤醒线程
{                                               // 中注 · 开始第 123 行的代码块
    BaseType_t xHigherPriorityTaskWoken = pdFALSE; // 中注 · 初始假设没有更高优先级线程因此就绪

    // Wake & invoke thread IMMEDIATELY.        // 中注 · 作者希望立刻调度控制线程
    vTaskNotifyGiveFromISR(TaskHandle_t(controlLoopFixUpdateHandle), &xHigherPriorityTaskWoken); // 中注 · 从中断给周期控制任务发通知，记录是否需要切换任务
    portYIELD_FROM_ISR(xHigherPriorityTaskWoken); // 中注 · 退出中断时若有必要立即切换到高优先级线程
}                                               // 中注 · 结束第 124 行开启的代码块

osThreadId_t rgbTaskHandle;                     // 中注 · 保存灯效任务句柄
void ThreadRGBUpdate(void* argument) {          // 中注 · 灯效线程入口
    for (;;) {                                  // 中注 · 持续刷新 RGB 灯
        if (dummy.GetRGBEnabled())              // 中注 · 查询灯效开关
        {                                       // 中注 · 开始第 135 行的代码块
            rgb.Run((RGB::Rgb_style_t)dummy.GetRGBMode()); // 中注 · 将数字转换为样式枚举并运行该灯效
            osDelay(30);                        // 中注 · 让出 CPU 30 个系统节拍
        }else                                   // 中注 · 关闭灯效时
        {                                       // 中注 · 开始第 139 行的代码块
            rgb.Run(RGB::ALLOff);               // 中注 · 请求 ALLOff，但 rgb.cpp 的 Run 没有对应分支，会直接返回
            osDelay(30);                        // 中注 · 关闭时也要等待，避免空转
        }                                       // 中注 · 结束第 140 行开启的代码块
    }                                           // 中注 · 结束第 134 行开启的代码块
}                                               // 中注 · 结束第 133 行开启的代码块

void HAL_TIM_PWM_PulseFinishedCallback(TIM_HandleTypeDef *htim) // 中注 · PWM 数据发送完成后 HAL 调用此函数
{                                               // 中注 · 开始第 147 行的代码块
    if(htim->Instance==TIM2)                    // 中注 · 只处理来自 TIM2 的事件
    {                                           // 中注 · 开始第 149 行的代码块
        HAL_TIM_PWM_Stop_DMA(&htim2, TIM_CHANNEL_4); // 中注 · 停止 TIM2 第四通道的 PWM 数据搬运
        rgb.Interrupt(1);                       // 中注 · 通知 RGB 对象本次传输已完成
    }                                           // 中注 · 结束第 150 行开启的代码块
}                                               // 中注 · 结束第 148 行开启的代码块

/* Default Entry -------------------------------------------------------*/ // 中注 · 应用层启动入口
void Main(void)                                 // 中注 · 注意大写 Main 是项目入口，底层另有 C 语言 main
{                                               // 中注 · 开始第 157 行的代码块
    // Init all communication staff, including USB-CDC/VCP/UART/CAN etc. // 中注 · 首先准备各种通信接口
    InitCommunication();                        // 中注 · 初始化通信子系统，供后续任务收发数据

    // Init Robot.                              // 中注 · 准备机械臂对象的运行参数
    dummy.Init();                               // 中注 · 设置模式及速度，模式初始化内会发加速度设置

    // Init IMU.                                // 中注 · 开始初始化惯性传感器
    do                                          // 中注 · 先尝试一次再检测连接结果
    {                                           // 中注 · 开始第 166 行的代码块
        mpu6050.Init();                         // 中注 · 调用 MPU6050 初始化
        osDelay(100);                           // 中注 · 每轮留出 100 个节拍
    } while (!mpu6050.testConnection());        // 中注 · 如果连接测试一直失败，后面的线程将无法创建
    mpu6050.InitFilter(200, 100, 50);           // 中注 · 将三个滤波配置值传给传感器

    // Init OLED 128x80.                        // 中注 · 准备 128×80 显示屏
    oled.Init();                                // 中注 · 向屏幕发送初始化序列
    pwm.Start();                                // 中注 · 启动板上的 PWM 输出

    // Init & Run User Threads.                 // 中注 · 创建用户线程，后面分别给出栈大小和优先级
    const osThreadAttr_t controlLoopTask_attributes = { // 中注 · 定义周期控制任务的属性
        .name = "ControlLoopFixUpdateTask",     // 中注 · 设定调试器中可见的任务名
        .stack_size = 2000,                     // 中注 · 分配 2000 字节栈
        .priority = (osPriority_t) osPriorityRealtime, // 中注 · 周期控制使用实时优先级
    };                                          // 中注 · 结束第 178 行开启的定义或初始化
    controlLoopFixUpdateHandle = osThreadNew(ThreadControlLoopFixUpdate, nullptr, // 中注 · 指定控制线程入口并传入空参数
                                             &controlLoopTask_attributes); // 中注 · 使用刚才的属性创建任务并保存其句柄

    const osThreadAttr_t ControlLoopUpdateTask_attributes = { // 中注 · 配置命令解析任务
        .name = "ControlLoopUpdateTask",        // 中注 · 设置线程名
        .stack_size = 2000,                     // 中注 · 设栈为 2000 字节
        .priority = (osPriority_t) osPriorityNormal, // 中注 · 命令解析使用普通优先级
    };                                          // 中注 · 结束第 186 行开启的定义或初始化
    ControlLoopUpdateHandle = osThreadNew(ThreadControlLoopUpdate, nullptr, // 中注 · 创建处理命令的线程，未附带额外参数
                                          &ControlLoopUpdateTask_attributes); // 中注 · 绑定其属性并存储线程句柄

    const osThreadAttr_t oledTask_attributes = { // 中注 · 开始设置屏幕线程属性
        .name = "OledTask",                     // 中注 · 指定 OLED 线程名
        .stack_size = 2000,                     // 中注 · 实际配置栈为 2000 字节
        .priority = (osPriority_t) osPriorityNormal,   // should >= Normal // 中注 · 设为普通优先级
    };                                          // 中注 · 结束第 194 行开启的定义或初始化
    oledTaskHandle = osThreadNew(ThreadOledUpdate, nullptr, &oledTask_attributes); // 中注 · 创建显示线程，入口为上面的 ThreadOledUpdate

    const osThreadAttr_t rgbTask_attributes = { // 中注 · 定义灯效线程的属性
            .name = "RGBTask",                  // 中注 · 给灯效任务命名
            .stack_size = 2000,                 // 中注 · 分配 2000 字节栈
            .priority = (osPriority_t) osPriorityNormal,   // should >= Normal // 中注 · 按普通优先级调度
    };                                          // 中注 · 结束第 201 行开启的定义或初始化
    rgbTaskHandle = osThreadNew(ThreadRGBUpdate, nullptr, &rgbTask_attributes); // 中注 · 创建灯效线程并保存句柄

    // Start Timer Callbacks.                   // 中注 · 控制线程存在后再让定时器唤醒它
    timerCtrlLoop.SetCallback(OnTimer7Callback); // 中注 · 注册第 123 行的回调函数
    timerCtrlLoop.Start();                      // 中注 · 启动控制定时器

    // System started, light switch-led up.     // 中注 · 作者用指示灯表示启动流程已走到末尾
    Respond(*uart4StreamOutputPtr, "[sys] Heap remain: %d Bytes\n", xPortGetMinimumEverFreeHeapSize()); // 中注 · 向 UART4 打印运行以来空闲堆内存的最小值，单位字节
    pwm.SetDuty(PWM::CH_A1, 0.5);               // 中注 · 将 A1 通道占空比设置为 50%
}                                               // 中注 · 结束第 158 行开启的代码块

