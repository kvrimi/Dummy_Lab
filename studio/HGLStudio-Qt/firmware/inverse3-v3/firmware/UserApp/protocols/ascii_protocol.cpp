#include "common_inc.h"                         // 中注 · 引入工程共享的外设声明与应用类

extern DummyRobot dummy;                        // 中注 · 引用 main.cpp 中已经构造的全局机械臂

void OnUsbAsciiCmd(const char* _cmd, size_t _len, StreamSink &_responseChannel) // 中注 · USB 文本命令入口，参数是文本、长度、回复通道。下文未用长度限制读取
{                                               // 中注 · 开始第 5 行的代码块
    uint8_t  i;                                 // 中注 · 声明了一个局部计数变量，实际未使用
    /*---------------------------- ↓ Add Your CMDs Here ↓ -----------------------------*/ // 中注 · 作者预留的 USB 命令扩展区开始
    if (_cmd[0] == '!' )                        // 中注 · 首字符是感叹号时进入直接控制分支
    {                                           // 中注 · 开始第 9 行的代码块
        std::string s(_cmd);                    // 中注 · 按零结尾的字符串复制命令，要求输入已正确终止
        if (s.find("STOP") != std::string::npos) // 中注 · 按子串查找 STOP，并非要求整行完全相等
        {                                       // 中注 · 开始第 12 行的代码块
            dummy.commandHandler.EmergencyStop(); // 中注 · 以当前角为目标并清队列。此调用没有广播失能
            Respond(_responseChannel, "Stopped ok"); // 中注 · 向收到命令的通道返回停止提示
        } else if (s.find("START") != std::string::npos) // 中注 · 上一个条件不成立才查找 START
        {                                       // 中注 · 开始第 16 行的代码块
            dummy.SetEnable(true);              // 中注 · 向全体电机请求使能，同时置本地标志
            Respond(_responseChannel, "Started ok"); // 中注 · 发出启动提示，此处未读取六轴的使能状态
        } else if (s.find("HOME") != std::string::npos) // 中注 · 查找回到 L 形姿态的关键字
        {                                       // 中注 · 开始第 20 行的代码块
            dummy.Homing();                     // 中注 · 执行预定角度的回位动作，内部会等待完成位
            Respond(_responseChannel, "Started ok"); // 中注 · 回位后复用了启动提示文本
        } else if (s.find("CALIBRATION") != std::string::npos) // 中注 · 匹配零点校准分支
        {                                       // 中注 · 开始第 24 行的代码块
            dummy.CalibrateHomeOffset();        // 中注 · 进入可能改变零点、运动和重启的过程
            Respond(_responseChannel, "calibration ok"); // 中注 · 若函数返回才会回复，前面的复位可能使本行无法执行
        } else if (s.find("RESET") != std::string::npos) // 中注 · 匹配 RESET，在此表示回到收纳姿态
        {                                       // 中注 · 开始第 28 行的代码块
            dummy.Resting();                    // 中注 · 规划收纳动作并等待完成
            Respond(_responseChannel, "Started ok"); // 中注 · 复用启动提示文本
        } else if (s.find("DISABLE") != std::string::npos) // 中注 · 匹配失能请求
        {                                       // 中注 · 开始第 32 行的代码块
            dummy.SetEnable(false);             // 中注 · 向所有轴请求失能，并修改软件标志
            Respond(_responseChannel, "Disabled ok"); // 中注 · 向调用方发送失能提示
        } else if (s.find("OPEN") != std::string::npos) // 中注 · BIN 0x14514。仅 USB 的感叹号分支在 DISABLE 之后查找 OPEN 子串。
        {                                            // 中注 · 打开夹爪的处理分支开始。
            dummy.hand->SetAngle(30);                // 中注 · BIN 0x14526～0x1452E。取夹爪对象并请求 30°，这行有实际动作。
            Respond(_responseChannel, "30 ok");      // 中注 · 原样回复 30 ok。这里没有读取夹爪的实际角度。
        } else if (s.find("CLOSE") != std::string::npos) // 中注 · BIN 0x145C0。在 OPEN 未命中时继续匹配 CLOSE。
        {                                            // 中注 · 关闭夹爪的处理分支开始。
            dummy.hand->SetAngle(0);                 // 中注 · BIN 0x145D8～0x145DC。向夹爪请求 0°。
            Respond(_responseChannel, "0 ok");       // 中注 · BIN 0x145E0。原样回复 0 ok，未检查是否到位。
        }                                            // 中注 · 结束夹爪关闭命令的处理。
    } else if (_cmd[0] == '#')                  // 中注 · 井号进入查询或参数设置分支，USB 此处未检查使能
    {                                           // 中注 · 开始第 45 行的代码块
        std::string s(_cmd);                    // 中注 · 复制字符串以使用 find 查询关键字
        if (s.find("GETJPOS") != std::string::npos) // 中注 · 识别关节角查询
        {                                       // 中注 · 开始第 48 行的代码块
            Respond(_responseChannel, "ok %.2f %.2f %.2f %.2f %.2f %.2f", // 中注 · 准备 ok 加六个保留两位小数的数值
                    dummy.currentJoints.a[0], dummy.currentJoints.a[1], // 中注 · 读取 J1、J2 缓存角，单位为度
                    dummy.currentJoints.a[2], dummy.currentJoints.a[3], // 中注 · 读取 J3、J4 缓存角
                    dummy.currentJoints.a[4], dummy.currentJoints.a[5]); // 中注 · 读取 J5、J6 并回复，未等新一轮 CAN 反馈
        } else if (s.find("GETLPOS") != std::string::npos) // 中注 · 识别笛卡尔位姿查询
        {                                       // 中注 · 开始第 54 行的代码块
            dummy.UpdateJointPose6D();          // 中注 · 先由当前关节角计算末端位姿
            Respond(_responseChannel, "ok %.2f %.2f %.2f %.2f %.2f %.2f", // 中注 · 按两位小数输出六个分量
                    dummy.currentPose6D.X, dummy.currentPose6D.Y, // 中注 · 先给出 X、Y，单位毫米
                    dummy.currentPose6D.Z, dummy.currentPose6D.A, // 中注 · 再给出 Z 毫米和 A 角度
                    dummy.currentPose6D.B, dummy.currentPose6D.C); // 中注 · 最后是 B、C 角度
        } else if (s.find("SET_DCE_KP") != std::string::npos) // 中注 · 识别写入 DCE 比例系数的请求
        {                                       // 中注 · 开始第 61 行的代码块
            uint32_t kp;                        // 中注 · 变量名为 kp，本分支用它保存 KP，尚未初始化
            uint32_t node;                      // 中注 · 暂存节点号，尚未初始化
            sscanf(_cmd, "#SET_DCE_KP %lu %lu", &node, &kp); // 中注 · 按十进制读取节点和 KP，此处未检查是否成功读到两项
            if (node >= 1 & node <= 6){         // 中注 · 两次比较结果按位与，要求节点在 1～6 之间
                dummy.motorJ[node]->SetDceKp(kp); // 中注 · 向指定驱动下发 KP，底层将保存标志置 1
                Respond(_responseChannel, "ok SET MOTOR [%lu] DCE_KP [%lu]", node, kp); // 中注 · 回显节点和输入值，未从驱动读回核验
            }                                   // 中注 · 结束第 66 行开启的代码块
            else {                              // 中注 · 处理超出节点范围的情况
                Respond(_responseChannel, "error SET MOTOR [%lu] DCE_KP [%lu] is wrong", node, kp); // 中注 · 报告输入错误
            }                                   // 中注 · 结束第 70 行开启的代码块
        } else if (s.find("SET_DCE_KI") != std::string::npos) // 中注 · 识别写入 DCE 积分系数的请求
        {                                       // 中注 · 开始第 73 行的代码块
            uint32_t kp;                        // 中注 · 变量名为 kp，本分支用它保存 KI，尚未初始化
            uint32_t node;                      // 中注 · 暂存节点号，尚未初始化
            sscanf(_cmd, "#SET_DCE_KI %lu %lu", &node, &kp); // 中注 · 按十进制读取节点和 KI，此处未检查是否成功读到两项
            if (node >= 1 & node <= 6){         // 中注 · 两次比较结果按位与，要求节点在 1～6 之间
                dummy.motorJ[node]->SetDceKi(kp); // 中注 · 向指定驱动下发 KI，底层将保存标志置 1
                Respond(_responseChannel, "ok SET MOTOR [%lu] DCE_KI [%lu]", node, kp); // 中注 · 回显节点和输入值，未从驱动读回核验
            }                                   // 中注 · 结束第 78 行开启的代码块
            else {                              // 中注 · 处理超出节点范围的情况
                Respond(_responseChannel, "error SET MOTOR [%lu] DCE_KI [%lu] is wrong", node, kp); // 中注 · 报告输入错误
            }                                   // 中注 · 结束第 82 行开启的代码块
        } else if (s.find("SET_DCE_KD") != std::string::npos) // 中注 · 识别写入 DCE 微分系数的请求
        {                                       // 中注 · 开始第 85 行的代码块
            uint32_t kp;                        // 中注 · 变量名为 kp，本分支用它保存 KD，尚未初始化
            uint32_t node;                      // 中注 · 暂存节点号，尚未初始化
            sscanf(_cmd, "#SET_DCE_KD %lu %lu", &node, &kp); // 中注 · 按十进制读取节点和 KD，此处未检查是否成功读到两项
            if (node >= 1 & node <= 6){         // 中注 · 两次比较结果按位与，要求节点在 1～6 之间
                dummy.motorJ[node]->SetDceKd(kp); // 中注 · 向指定驱动下发 KD，底层将保存标志置 1
                Respond(_responseChannel, "ok SET MOTOR [%lu] DCE_KD [%lu]", node, kp); // 中注 · 回显节点和输入值，未从驱动读回核验
            }                                   // 中注 · 结束第 90 行开启的代码块
            else {                              // 中注 · 处理超出节点范围的情况
                Respond(_responseChannel, "error SET MOTOR [%lu] DCE_KD [%lu] is wrong", node, kp); // 中注 · 报告输入错误
            }                                   // 中注 · 结束第 94 行开启的代码块
        } else if (s.find("REBOOT") != std::string::npos) // 中注 · 识别单个驱动重启请求
        {                                       // 中注 · 开始第 97 行的代码块
            uint32_t node;                      // 中注 · 暂存要重启的节点编号
            sscanf(_cmd, "#REBOOT %lu", &node); // 中注 · 从字符串读无符号整数，未检查转换结果
            if (node >= 1 & node <= 6){         // 中注 · 判断节点是否在 1～6，两边比较结果做按位与
                dummy.motorJ[node]->Reboot();   // 中注 · 向指定电机发送重启请求
                Respond(_responseChannel, "ok REBOOT MOTOR [%lu]", node); // 中注 · 报告发出了哪个节点的重启请求
            }                                   // 中注 · 结束第 101 行开启的代码块
            else {                              // 中注 · 处理范围外的节点编号
                Respond(_responseChannel, "error REBOOT MOTOR [%lu] is wrong", node); // 中注 · 向发送方报告节点错误
            }                                   // 中注 · 结束第 105 行开启的代码块
        }else if (s.find("CMDMODE") != std::string::npos) // 中注 · 匹配模式切换关键字
        {                                       // 中注 · 开始第 108 行的代码块
            uint32_t mode;                      // 中注 · 存放输入的模式编号
            sscanf(_cmd, "#CMDMODE %lu", &mode); // 中注 · 读取编号，未验证 sscanf 成功数
            dummy.SetCommandMode(mode);         // 中注 · 让机械臂检查模式范围并设置对应参数
            Respond(_responseChannel, "ok Set command mode to [%lu]", mode); // 中注 · 回显输入值，未核验最终模式
        } else                                  // 中注 · 上述井号关键字都未匹配时
            Respond(_responseChannel, "ok");    // 中注 · 未知命令也可能收到 ok，不能凭此断定操作成功
    } else if (_cmd[0] == '>' || _cmd[0] == '@' || _cmd[0] == '&') // 中注 · 三种运动前缀均走异步队列
    {                                           // 中注 · 开始第 116 行的代码块
        uint32_t freeSize = dummy.commandHandler.Push(_cmd); // 中注 · 尝试把原始命令放入队列，取得剩余容量或错误码
        Respond(_responseChannel, "%d", freeSize); // 中注 · 回复队列剩余数，255 表示入队失败，并非到位应答
    }                                           // 中注 · 结束第 117 行开启的代码块

/*---------------------------- ↑ Add Your CMDs Here ↑ -----------------------------*/ // 中注 · 用户命令定义区结束
}                                               // 中注 · 结束第 6 行开启的代码块


void OnUart4AsciiCmd(const char* _cmd, size_t _len, StreamSink &_responseChannel) // 中注 · UART4 的独立解析入口，与 USB 并不完全相同
{                                               // 中注 · 开始第 126 行的代码块
    /*---------------------------- ↓ Add Your CMDs Here ↓ -----------------------------*/ // 中注 · UART4 命令扩展区开始
    if (_cmd[0] == '!' || !dummy.IsEnabled())   // 中注 · 感叹号或软件未使能都会进入此分支，因此未使能时普通查询也进不了后面的井号分支
    {                                           // 中注 · 开始第 129 行的代码块
        std::string s(_cmd);                    // 中注 · 按零结尾的字符串复制命令，要求输入已正确终止
        if (s.find("STOP") != std::string::npos) // 中注 · 按子串查找 STOP，并非要求整行完全相等
        {                                       // 中注 · 开始第 132 行的代码块
            dummy.commandHandler.EmergencyStop(); // 中注 · 以当前角为目标并清队列。此调用没有广播失能
            Respond(_responseChannel, "Stopped ok"); // 中注 · 向收到命令的通道返回停止提示
        } else if (s.find("START") != std::string::npos) // 中注 · 上一个条件不成立才查找 START
        {                                       // 中注 · 开始第 136 行的代码块
            dummy.SetEnable(true);              // 中注 · 向全体电机请求使能，同时置本地标志
            Respond(_responseChannel, "Started ok"); // 中注 · 发出启动提示，此处未读取六轴的使能状态
        } else if (s.find("HOME") != std::string::npos) // 中注 · 查找回到 L 形姿态的关键字
        {                                       // 中注 · 开始第 140 行的代码块
            dummy.Homing();                     // 中注 · 执行预定角度的回位动作，内部会等待完成位
            Respond(_responseChannel, "Started ok"); // 中注 · 回位后复用了启动提示文本
        } else if (s.find("CALIBRATION") != std::string::npos) // 中注 · 匹配零点校准分支
        {                                       // 中注 · 开始第 144 行的代码块
            dummy.CalibrateHomeOffset();        // 中注 · 进入可能改变零点、运动和重启的过程
            Respond(_responseChannel, "calibration ok"); // 中注 · 若函数返回才会回复，前面的复位可能使本行无法执行
        } else if (s.find("RESET") != std::string::npos) // 中注 · 匹配 RESET，在此表示回到收纳姿态
        {                                       // 中注 · 开始第 148 行的代码块
            dummy.Resting();                    // 中注 · 规划收纳动作并等待完成
            Respond(_responseChannel, "Started ok"); // 中注 · 复用启动提示文本
        } else if (s.find("DISABLE") != std::string::npos) // 中注 · 匹配失能请求
        {                                       // 中注 · 开始第 152 行的代码块
            dummy.SetEnable(false);             // 中注 · 向所有轴请求失能，并修改软件标志
            Respond(_responseChannel, "Disabled ok"); // 中注 · 向调用方发送失能提示
        }                                       // 中注 · 结束第 153 行开启的代码块
    } else if (_cmd[0] == '#')                  // 中注 · 已使能且未进入上面的控制分支时才检查井号
    {                                           // 中注 · 开始第 157 行的代码块
        std::string s(_cmd);                    // 中注 · 复制字符串以使用 find 查询关键字
        if (s.find("GETJPOS") != std::string::npos) // 中注 · 识别关节角查询
        {                                       // 中注 · 开始第 160 行的代码块
            Respond(_responseChannel, "ok %.2f %.2f %.2f %.2f %.2f %.2f", // 中注 · 准备 ok 加六个保留两位小数的数值
                    dummy.currentJoints.a[0], dummy.currentJoints.a[1], // 中注 · 读取 J1、J2 缓存角，单位为度
                    dummy.currentJoints.a[2], dummy.currentJoints.a[3], // 中注 · 读取 J3、J4 缓存角
                    dummy.currentJoints.a[4], dummy.currentJoints.a[5]); // 中注 · 读取 J5、J6 并回复，未等新一轮 CAN 反馈
        } else if (s.find("GETLPOS") != std::string::npos) // 中注 · 识别笛卡尔位姿查询
        {                                       // 中注 · 开始第 166 行的代码块
            dummy.UpdateJointPose6D();          // 中注 · 先由当前关节角计算末端位姿
            Respond(_responseChannel, "ok %.2f %.2f %.2f %.2f %.2f %.2f", // 中注 · 按两位小数输出六个分量
                    dummy.currentPose6D.X, dummy.currentPose6D.Y, // 中注 · 先给出 X、Y，单位毫米
                    dummy.currentPose6D.Z, dummy.currentPose6D.A, // 中注 · 再给出 Z 毫米和 A 角度
                    dummy.currentPose6D.B, dummy.currentPose6D.C); // 中注 · 最后是 B、C 角度
        } else if (s.find("CMDMODE") != std::string::npos) // 中注 · 匹配模式切换关键字
        {                                       // 中注 · 开始第 173 行的代码块
            uint32_t mode;                      // 中注 · 存放输入的模式编号
            sscanf(_cmd, "#CMDMODE %lu", &mode); // 中注 · 读取编号，未验证 sscanf 成功数
            dummy.SetCommandMode(mode);         // 中注 · 让机械臂检查模式范围并设置对应参数
            Respond(_responseChannel, "Set command mode to [%lu]", mode); // 中注 · 回显输入值，未核验最终模式
        } else                                  // 中注 · 上述井号关键字都未匹配时
            Respond(_responseChannel, "ok");    // 中注 · 未知命令也可能收到 ok，不能凭此断定操作成功
    } else if (_cmd[0] == '>' || _cmd[0] == '@' || _cmd[0] == '&') // 中注 · 三种运动前缀均走异步队列
    {                                           // 中注 · 开始第 181 行的代码块
        uint32_t freeSize = dummy.commandHandler.Push(_cmd); // 中注 · 尝试把原始命令放入队列，取得剩余容量或错误码
        Respond(_responseChannel, "%d", freeSize); // 中注 · 回复队列剩余数，255 表示入队失败，并非到位应答
    }                                           // 中注 · 结束第 182 行开启的代码块
/*---------------------------- ↑ Add Your CMDs Here ↑ -----------------------------*/ // 中注 · 用户命令定义区结束
}                                               // 中注 · 结束第 127 行开启的代码块


void OnUart5AsciiCmd(const char* _cmd, size_t _len, StreamSink &_responseChannel) // 中注 · UART5 入口目前没有实现具体命令
{                                               // 中注 · 开始第 190 行的代码块
    /*---------------------------- ↓ Add Your CMDs Here ↓ -----------------------------*/ // 中注 · UART5 预留命令区开始

/*---------------------------- ↑ Add Your CMDs Here ↑ -----------------------------*/ // 中注 · UART5 预留命令区结束
}                                               // 中注 · 结束第 191 行开启的代码块
