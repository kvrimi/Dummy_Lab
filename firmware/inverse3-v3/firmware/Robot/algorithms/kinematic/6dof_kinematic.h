#ifndef DOF6_KINEMATIC_SOLVER_H                 // 中注 · 检查本头文件的保护宏，防止被重复展开
#define DOF6_KINEMATIC_SOLVER_H                 // 中注 · 定义头文件保护宏，同一编译单元再次包含时将跳过正文

#include "stm32f405xx.h"                        // 中注 · 引入STM32F405 芯片寄存器和基础类型
#include "arm_math.h"                           // 中注 · 引入ARM 数学库的单精度三角函数
#include "memory.h"                             // 中注 · 引入memcpy 等内存操作函数

class DOF6Kinematic                             // 中注 · 封装六轴几何模型、关节数据和正逆解算法
{                                               // 中注 · 开始第 8 行的代码块
private:                                        // 中注 · 后续成员仅供类自身及其友元访问
    const float RAD_TO_DEG = 57.295777754771045f; // 中注 · 约等于 180 除以 π，弧度乘它可得到度

    // DH parameters                            // 中注 · 下方六个尺寸用于构造 DH 表
    struct ArmConfig_t                          // 中注 · 保存各段几何参数，本工程以米为单位
    {                                           // 中注 · 开始第 14 行的代码块
        float L_BASE;                           // 中注 · 基座到肩部的高度
        float D_BASE;                           // 中注 · 肩部相对底座旋转轴的水平偏距
        float L_ARM;                            // 中注 · 肩到肘的上臂长度
        float L_FOREARM;                        // 中注 · 前臂沿轴向的长度分量
        float D_ELBOW;                          // 中注 · 肘部与前臂轴线间的偏距
        float L_WRIST;                          // 中注 · 腕心到末端的轴向距离
    };                                          // 中注 · 结束第 15 行开启的定义或初始化
    ArmConfig_t armConfig;                      // 中注 · 保存当前机械臂的尺寸

    float DH_matrix[6][4] = {0}; // home,d,a,alpha // 中注 · 每行对应一个关节，四列为角偏置、轴向距离、连杆长度、扭转角
    float L1_base[3] = {0};                     // 中注 · 在坐标系 1 中表示基座到肩的向量
    float L2_arm[3] = {0};                      // 中注 · 在坐标系 2 中表示肩到肘的向量
    float L3_elbow[3] = {0};                    // 中注 · 在坐标系 3 中表示肘到腕的向量
    float L6_wrist[3] = {0};                    // 中注 · 在末端坐标系中表示腕到工具端的向量

    float l_se_2;                               // 中注 · 肩肘距离的平方
    float l_se;                                 // 中注 · 肩到肘的直线距离
    float l_ew_2;                               // 中注 · 肘腕距离的平方，含偏距
    float l_ew;                                 // 中注 · 肘到腕的直线距离
    float atan_e;                               // 中注 · 肘偏距引入的几何修正角

public:                                         // 中注 · 后续成员可从类的外部使用
    struct Joint6D_t                            // 中注 · 用一个结构保存六个关节角
    {                                           // 中注 · 开始第 38 行的代码块
        Joint6D_t()                             // 中注 · 声明无参构造函数
        = default;                              // 中注 · 采用编译器默认实现，数组是否清零还要看初始化方式

        Joint6D_t(float a1, float a2, float a3, float a4, float a5, float a6) // 中注 · 依次接收六个关节角
            : a{a1, a2, a3, a4, a5, a6}         // 中注 · 按 J1～J6 的顺序初始化数组
        {}                                      // 中注 · 初始化列表已完成赋值，函数体为空

        float a[6];                             // 中注 · 六个角共用一块连续存储空间

        friend Joint6D_t operator-(const Joint6D_t &_joints1, const Joint6D_t &_joints2); // 中注 · 允许对两组角逐轴相减，供规划器计算角差
    };                                          // 中注 · 结束第 39 行开启的定义或初始化

    struct Pose6D_t                             // 中注 · 定义包含位置和姿态的六维数据类型
    {                                           // 中注 · 开始第 52 行的代码块
        Pose6D_t()                              // 中注 · 声明无参构造
        = default;                              // 中注 · 成员按各自的默认初始化规则创建

        Pose6D_t(float x, float y, float z, float a, float b, float c) // 中注 · 从三维位置和三个欧拉角构造位姿
            : X(x), Y(y), Z(z), A(a), B(b), C(c), hasR(false) // 中注 · 写入六个值，并表示尚未提供旋转矩阵
        {}                                      // 中注 · 无需额外的初始化操作

        float X{}, Y{}, Z{};                    // 中注 · 保存三个位置分量，单位取决于接口
        float A{}, B{}, C{};                    // 中注 · 按 X、Y、Z 轴顺序保存姿态角
        float R[9]{};                           // 中注 · 按行存放 3×3 旋转矩阵

        // if Pose was calculated by FK then it's true automatically (so that no need to do extra calc), // 中注 · 原注释期望正解自动标记矩阵有效，但本版 SolveFK 只复制矩阵
        // otherwise if manually set params then it should be set to false. // 中注 · 直接输入欧拉角时需让求解器重新生成矩阵
        bool hasR{};                            // 中注 · 为真时逆解直接信任 R，默认是假
    };                                          // 中注 · 结束第 53 行开启的定义或初始化

    struct IKSolves_t                           // 中注 · 保存多组逆解和各部分的解状态
    {                                           // 中注 · 开始第 70 行的代码块
        Joint6D_t config[8];                    // 中注 · 两种底座方向 × 两种肘形 × 两种腕形
        char solFlag[8][3];                     // 中注 · 每组记录底座、臂部、手腕的状态，代码使用 1、0、−1
    };                                          // 中注 · 结束第 71 行开启的定义或初始化

    DOF6Kinematic(float L_BS, float D_BS, float L_AM, float L_FA, float D_EW, float L_WT); // 中注 · 用六个几何长度构造求解器

    bool SolveFK(const Joint6D_t &_inputJoint6D, Pose6D_t &_outputPose6D); // 中注 · 正解从关节角得到末端位姿，结果通过引用传回

    bool SolveIK(const Pose6D_t &_inputPose6D, const Joint6D_t &_lastJoint6D, IKSolves_t &_outputSolves); // 中注 · 逆解按目标位姿和参考关节值求候选解
};                                              // 中注 · 结束第 9 行开启的定义或初始化

#endif //DOF6_KINEMATIC_SOLVER_H                // 中注 · 结束从第 1 行开始的条件编译
