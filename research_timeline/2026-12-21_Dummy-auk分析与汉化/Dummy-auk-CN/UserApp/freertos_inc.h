#ifndef __FREERTOS_H                            // 中注 · 检查本头文件的保护宏，防止被重复展开
#define __FREERTOS_H                            // 中注 · 定义头文件保护宏，同一编译单元再次包含时将跳过正文

#ifdef __cplusplus                              // 中注 · 仅当使用 C++ 编译器时处理下面的内容
extern "C" {                                    // 中注 · 后续声明使用 C 链接名，便于 C 与 C++ 互相调用
#endif                                          // 中注 · 结束从第 4 行开始的条件编译

// List of semaphores                           // 中注 · 下面声明各模块共享的信号量句柄
extern osSemaphoreId sem_usb_irq;               // 中注 · USB 中断任务使用的信号量
extern osSemaphoreId sem_uart4_dma;             // 中注 · UART4 直接内存传输的同步信号量
extern osSemaphoreId sem_uart5_dma;             // 中注 · UART5 直接内存传输的同步信号量
extern osSemaphoreId sem_usb_rx;                // 中注 · USB 接收同步信号量
extern osSemaphoreId sem_usb_tx;                // 中注 · USB 发送同步信号量
extern osSemaphoreId sem_can1_tx;               // 中注 · CAN1 发送同步信号量
extern osSemaphoreId sem_can2_tx;               // 中注 · CAN2 发送同步信号量

// List of Tasks                                // 中注 · 接下来声明各线程的句柄
/*--------------------------------- System Tasks -------------------------------------*/ // 中注 · 系统后台任务
extern osThreadId_t defaultTaskHandle;      // Usage: 2000 Bytes stack // 中注 · 引用默认任务句柄
extern osThreadId_t commTaskHandle;         // Usage: 48000 Bytes stack // 中注 · 通信任务句柄
extern osThreadId_t usbIrqTaskHandle;       // Usage: 512  Bytes stack // 中注 · USB 中断处理任务句柄
extern osThreadId_t usbServerTaskHandle;    // Usage: 2048 Bytes stack // 中注 · USB 服务线程句柄
extern osThreadId_t uartServerTaskHandle;   // Usage: 2048 Bytes stack // 中注 · 串口服务线程句柄

/*---------------------------------- User Tasks --------------------------------------*/ // 中注 · 用户应用任务
extern osThreadId_t oledTaskHandle;         // Usage: 4000 Bytes stack // 中注 · 显示线程句柄，栈大小以 main.cpp 的创建参数为准
extern osThreadId_t controlLoopFixUpdateHandle;  // Usage: 4000 Bytes stack // 中注 · 周期控制任务句柄，定时器回调通过它发通知

/*---------------- 60K (used) / 64K (for FreeRTOS on ccram) ------------------*/ // 中注 · 原作者记录的内存预算，实际占用需要运行测量


#ifdef __cplusplus                              // 中注 · 仅当使用 C++ 编译器时处理下面的内容
}                                               // 中注 · 结束第 5 行开启的代码块
#endif                                          // 中注 · 结束从第 32 行开始的条件编译

#endif                                          // 中注 · 结束从第 1 行开始的条件编译