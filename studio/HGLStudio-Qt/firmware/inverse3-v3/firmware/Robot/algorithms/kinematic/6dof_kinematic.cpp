#include "6dof_kinematic.h"                     // 中注 · 引入六轴求解器声明

inline float cosf(float x)                      // 中注 · 定义本文件使用的单精度余弦包装
{                                               // 中注 · 开始第 3 行的代码块
    return arm_cos_f32(x);                      // 中注 · 调用 CMSIS 数学库，输入为弧度
}                                               // 中注 · 结束第 4 行开启的代码块

inline float sinf(float x)                      // 中注 · 定义单精度正弦包装
{                                               // 中注 · 开始第 8 行的代码块
    return arm_sin_f32(x);                      // 中注 · 调用 CMSIS 的单精度正弦函数
}                                               // 中注 · 结束第 9 行开启的代码块

static void MatMultiply(const float* _matrix1, const float* _matrix2, float* _matrixOut, // 中注 · 通用矩阵乘法，三个指针分别指向左矩阵、右矩阵和输出
                        const int _m, const int _l, const int _n) // 中注 · 左矩阵 m×l，右矩阵 l×n，结果 m×n
{                                               // 中注 · 开始第 14 行的代码块
    float tmp;                                  // 中注 · 暂存一个结果元素的累加值
    int i, j, k;                                // 中注 · i 选行，j 选列，k 跨公共维度
    for (i = 0; i < _m; i++)                    // 中注 · 依次计算输出矩阵的每一行
    {                                           // 中注 · 开始第 18 行的代码块
        for (j = 0; j < _n; j++)                // 中注 · 当前行中逐列计算
        {                                       // 中注 · 开始第 20 行的代码块
            tmp = 0.0f;                         // 中注 · 新元素从零开始求和
            for (k = 0; k < _l; k++)            // 中注 · 遍历相乘的两组分量
            {                                   // 中注 · 开始第 23 行的代码块
                tmp += _matrix1[_l * i + k] * _matrix2[_n * k + j]; // 中注 · 取左矩阵第 i 行和右矩阵第 j 列做点积，数组按行展开
            }                                   // 中注 · 结束第 24 行开启的代码块
            _matrixOut[_n * i + j] = tmp;       // 中注 · 将点积写入结果的第 i 行第 j 列
        }                                       // 中注 · 结束第 21 行开启的代码块
    }                                           // 中注 · 结束第 19 行开启的代码块
}                                               // 中注 · 结束第 15 行开启的代码块

static void RotMatToEulerAngle(const float* _rotationM, float* _eulerAngles) // 中注 · 从旋转矩阵提取欧拉角，输出按 X、Y、Z 排列
{                                               // 中注 · 开始第 32 行的代码块
    float A, B, C, cb;                          // 中注 · 局部变量 A、B、C 分别表示绕 Z、Y、X 的角，cb 保存俯仰余弦

    if (fabs(_rotationM[6]) >= 1.0 - 0.0001)    // 中注 · 若第三行第一列接近正负 1，俯仰接近正负 90 度，另两个角无法独立确定
    {                                           // 中注 · 开始第 36 行的代码块
        if (_rotationM[6] < 0)                  // 中注 · 矩阵元素为负时对应正向俯仰
        {                                       // 中注 · 开始第 38 行的代码块
            A = 0.0f;                           // 中注 · 选择把绕 Z 的角固定为零，给出其中一种表示
            B = (float) M_PI_2;                 // 中注 · 俯仰设成正 π/2
            C = atan2f(_rotationM[1], _rotationM[4]); // 中注 · 利用矩阵剩余元素求绕 X 的角
        } else                                  // 中注 · 负向俯仰的奇异情形
        {                                       // 中注 · 开始第 43 行的代码块
            A = 0.0f;                           // 中注 · 同样将绕 Z 的角固定为零
            B = -(float) M_PI_2;                // 中注 · 俯仰设为负 π/2
            C = -atan2f(_rotationM[1], _rotationM[4]); // 中注 · 按另一方向求剩下的角
        }                                       // 中注 · 结束第 44 行开启的代码块
    } else                                      // 中注 · 普通姿态可以分别恢复三个角
    {                                           // 中注 · 开始第 49 行的代码块
        B = atan2f(-_rotationM[6], sqrtf(_rotationM[0] * _rotationM[0] + _rotationM[3] * _rotationM[3])); // 中注 · 用第一列的竖直分量和水平投影求俯仰
        cb = cosf(B);                           // 中注 · 缓存俯仰余弦
        A = atan2f(_rotationM[3] / cb, _rotationM[0] / cb); // 中注 · 消去俯仰影响后用 atan2 保留绕 Z 角的象限信息
        C = atan2f(_rotationM[7] / cb, _rotationM[8] / cb); // 中注 · 由第三行的后两个元素恢复绕 X 的角
    }                                           // 中注 · 结束第 50 行开启的代码块

    _eulerAngles[0] = C;                        // 中注 · 输出第一个角为绕 X 的角
    _eulerAngles[1] = B;                        // 中注 · 第二个角为绕 Y 的角
    _eulerAngles[2] = A;                        // 中注 · 最后一个角为绕 Z 的角
}                                               // 中注 · 结束第 33 行开启的代码块

static void EulerAngleToRotMat(const float* _eulerAngles, float* _rotationM) // 中注 · 将按 X、Y、Z 排列的欧拉角合成为 Rz × Ry × Rx
{                                               // 中注 · 开始第 62 行的代码块
    float ca, cb, cc, sa, sb, sc;               // 中注 · 缓存三个角的正余弦，避免重复计算

    cc = cosf(_eulerAngles[0]);                 // 中注 · 绕 X 角的余弦
    cb = cosf(_eulerAngles[1]);                 // 中注 · 绕 Y 角的余弦
    ca = cosf(_eulerAngles[2]);                 // 中注 · 绕 Z 角的余弦
    sc = sinf(_eulerAngles[0]);                 // 中注 · 绕 X 角的正弦
    sb = sinf(_eulerAngles[1]);                 // 中注 · 绕 Y 角的正弦
    sa = sinf(_eulerAngles[2]);                 // 中注 · 绕 Z 角的正弦

    _rotationM[0] = ca * cb;                    // 中注 · 末端坐标系在基座系中的旋转，输入 X 分量对输出 X 分量的系数
    _rotationM[1] = ca * sb * sc - sa * cc;     // 中注 · 末端坐标系在基座系中的旋转，输入 Y 分量对输出 X 分量的系数
    _rotationM[2] = ca * sb * cc + sa * sc;     // 中注 · 末端坐标系在基座系中的旋转，输入 Z 分量对输出 X 分量的系数
    _rotationM[3] = sa * cb;                    // 中注 · 末端坐标系在基座系中的旋转，输入 X 分量对输出 Y 分量的系数
    _rotationM[4] = sa * sb * sc + ca * cc;     // 中注 · 末端坐标系在基座系中的旋转，输入 Y 分量对输出 Y 分量的系数
    _rotationM[5] = sa * sb * cc - ca * sc;     // 中注 · 末端坐标系在基座系中的旋转，输入 Z 分量对输出 Y 分量的系数
    _rotationM[6] = -sb;                        // 中注 · 末端坐标系在基座系中的旋转，输入 X 分量对输出 Z 分量的系数
    _rotationM[7] = cb * sc;                    // 中注 · 末端坐标系在基座系中的旋转，输入 Y 分量对输出 Z 分量的系数
    _rotationM[8] = cb * cc;                    // 中注 · 末端坐标系在基座系中的旋转，输入 Z 分量对输出 Z 分量的系数
}                                               // 中注 · 结束第 63 行开启的代码块


DOF6Kinematic::DOF6Kinematic(float L_BS, float D_BS, float L_AM, float L_FA, float D_EW, float L_WT) // 中注 · 接收按米表示的六个机械尺寸
    : armConfig(ArmConfig_t{L_BS, D_BS, L_AM, L_FA, D_EW, L_WT}) // 中注 · 按构造参数顺序填充尺寸结构体
{                                               // 中注 · 开始第 86 行的代码块
    float tmp_DH_matrix[6][4] = {               // 中注 · 每一行先写 θ 偏置，再写 d、a 和 α，角用弧度
        {0.0f,            armConfig.L_BASE,    armConfig.D_BASE, -(float) M_PI_2}, // 中注 · 基座高作为 d，肩偏距作为 a，扭转 −90°
        {-(float) M_PI_2, 0.0f,                armConfig.L_ARM,  0.0f}, // 中注 · J2 自带 −90° 角偏置，上臂长度沿局部 X 轴
        {(float) M_PI_2,  armConfig.D_ELBOW,   0.0f,             (float) M_PI_2}, // 中注 · J3 角偏置和扭转均为 90°，轴向距离为肘偏距
        {0.0f,            armConfig.L_FOREARM, 0.0f,             -(float) M_PI_2}, // 中注 · J4 轴向距离为前臂长度，扭转 −90°
        {0.0f,            0.0f,                0.0f,             (float) M_PI_2}, // 中注 · J5 只引入 90° 扭转，无平移
        {0.0f,            armConfig.L_WRIST, 0.0f, 0.0f} // 中注 · J6 沿腕轴向工具端延伸腕长
    };                                          // 中注 · 结束第 88 行开启的定义或初始化
    memcpy(DH_matrix, tmp_DH_matrix, sizeof(tmp_DH_matrix)); // 中注 · 将整张临时表复制到求解器成员

    float tmp_L1_bs[3] = {armConfig.D_BASE, -armConfig.L_BASE, 0.0f}; // 中注 · 基座到肩的局部向量，负 Y 表示在这个局部坐标系中的高度方向
    memcpy(L1_base, tmp_L1_bs, sizeof(tmp_L1_bs)); // 中注 · 保存局部基座向量
    float tmp_L2_se[3] = {armConfig.L_ARM, 0.0f, 0.0f}; // 中注 · 上臂在第二坐标系沿正 X 轴
    memcpy(L2_arm, tmp_L2_se, sizeof(tmp_L2_se)); // 中注 · 保存肩肘向量
    float tmp_L3_ew[3] = {-armConfig.D_ELBOW, 0.0f, armConfig.L_FOREARM}; // 中注 · 肘到腕向量包含负 X 偏距和正 Z 前臂长度
    memcpy(L3_elbow, tmp_L3_ew, sizeof(tmp_L3_ew)); // 中注 · 保存肘腕向量
    float tmp_L6_wt[3] = {0.0f, 0.0f, armConfig.L_WRIST}; // 中注 · 末端相对腕心只沿局部 Z 轴偏移
    memcpy(L6_wrist, tmp_L6_wt, sizeof(tmp_L6_wt)); // 中注 · 保存腕心到末端的向量

    l_se_2 = armConfig.L_ARM * armConfig.L_ARM; // 中注 · 预存上臂长度平方，供余弦定理使用
    l_se = armConfig.L_ARM;                     // 中注 · 存下实际肩肘距离
    l_ew_2 = armConfig.L_FOREARM * armConfig.L_FOREARM + armConfig.D_ELBOW * armConfig.D_ELBOW; // 中注 · 用勾股定理求肘腕距离平方
    l_ew = 0;                                   // 中注 · 零表示还没求过肘腕长度，首次逆解再计算
    atan_e = 0;                                 // 中注 · 肘部补偿角也延后计算
}                                               // 中注 · 结束第 87 行开启的代码块

bool                                            // 中注 · 正解函数返回布尔量
DOF6Kinematic::SolveFK(const DOF6Kinematic::Joint6D_t &_inputJoint6D, DOF6Kinematic::Pose6D_t &_outputPose6D) // 中注 · 输入六轴角度，计算出的末端位姿写入输出引用
{                                               // 中注 · 开始第 115 行的代码块
    float q_in[6];                              // 中注 · 存放已从度换成弧度的关节角
    float q[6];                                 // 中注 · 存放加过 DH 角偏置的关节角
    float cosq, sinq;                           // 中注 · 复用当前关节角的余弦和正弦
    float cosa, sina;                           // 中注 · 复用当前连杆扭转角的余弦和正弦
    float P06[6];                               // 中注 · 前三项临时存位置，后三项存欧拉角
    float R06[9];                               // 中注 · 最终从末端到基座的 3×3 旋转矩阵
    float R[6][9];                              // 中注 · 六个关节各自相对上一坐标系的旋转矩阵
    float R02[9];                               // 中注 · 坐标系 2 到基座的旋转
    float R03[9];                               // 中注 · 坐标系 3 到基座的旋转
    float R04[9];                               // 中注 · 坐标系 4 到基座的旋转
    float R05[9];                               // 中注 · 坐标系 5 到基座的旋转
    float L0_bs[3];                             // 中注 · 基座到肩的向量，用基座坐标表示
    float L0_se[3];                             // 中注 · 肩到肘的向量，用基座坐标表示
    float L0_ew[3];                             // 中注 · 肘到腕的向量，用基座坐标表示
    float L0_wt[3];                             // 中注 · 腕到工具端的向量，用基座坐标表示

    for (int i = 0; i < 6; i++)                 // 中注 · 遍历输入的六个角度
        q_in[i] = _inputJoint6D.a[i] / RAD_TO_DEG; // 中注 · 除以每弧度对应的度数，得到弧度

    for (int i = 0; i < 6; i++)                 // 中注 · 建立六个相邻关节之间的旋转矩阵
    {                                           // 中注 · 开始第 136 行的代码块
        q[i] = q_in[i] + DH_matrix[i][0];       // 中注 · 在实际关节角上加本轴的固定安装偏置
        cosq = cosf(q[i]);                      // 中注 · 计算关节余弦
        sinq = sinf(q[i]);                      // 中注 · 计算关节正弦
        cosa = cosf(DH_matrix[i][3]);           // 中注 · 计算本行 DH 扭转角的余弦
        sina = sinf(DH_matrix[i][3]);           // 中注 · 计算扭转角正弦

        R[i][0] = cosq;                         // 中注 · 当前关节相对上一级的旋转，输入 X 分量对输出 X 分量的系数
        R[i][1] = -cosa * sinq;                 // 中注 · 当前关节相对上一级的旋转，输入 Y 分量对输出 X 分量的系数
        R[i][2] = sina * sinq;                  // 中注 · 当前关节相对上一级的旋转，输入 Z 分量对输出 X 分量的系数
        R[i][3] = sinq;                         // 中注 · 当前关节相对上一级的旋转，输入 X 分量对输出 Y 分量的系数
        R[i][4] = cosa * cosq;                  // 中注 · 当前关节相对上一级的旋转，输入 Y 分量对输出 Y 分量的系数
        R[i][5] = -sina * cosq;                 // 中注 · 当前关节相对上一级的旋转，输入 Z 分量对输出 Y 分量的系数
        R[i][6] = 0.0f;                         // 中注 · 当前关节相对上一级的旋转，输入 X 分量对输出 Z 分量的系数
        R[i][7] = sina;                         // 中注 · 当前关节相对上一级的旋转，输入 Y 分量对输出 Z 分量的系数
        R[i][8] = cosa;                         // 中注 · 当前关节相对上一级的旋转，输入 Z 分量对输出 Z 分量的系数
    }                                           // 中注 · 结束第 137 行开启的代码块

    MatMultiply(R[0], R[1], R02, 3, 3, 3);      // 中注 · 先合成关节 1 和 2 的旋转
    MatMultiply(R02, R[2], R03, 3, 3, 3);       // 中注 · 再乘关节 3 得到肘部的累计旋转
    MatMultiply(R03, R[3], R04, 3, 3, 3);       // 中注 · 继续乘关节 4
    MatMultiply(R04, R[4], R05, 3, 3, 3);       // 中注 · 继续乘关节 5
    MatMultiply(R05, R[5], R06, 3, 3, 3);       // 中注 · 乘关节 6，得到末端旋转

    MatMultiply(R[0], L1_base, L0_bs, 3, 3, 1); // 中注 · 把基座到肩的向量变换到基座系
    MatMultiply(R02, L2_arm, L0_se, 3, 3, 1);   // 中注 · 将上臂向量转到相同参考系
    MatMultiply(R03, L3_elbow, L0_ew, 3, 3, 1); // 中注 · 将含肘偏距的前臂向量也转到基座系
    MatMultiply(R06, L6_wrist, L0_wt, 3, 3, 1); // 中注 · 把腕部工具偏移转到基座系

    for (int i = 0; i < 3; i++)                 // 中注 · 依次处理 X、Y、Z
        P06[i] = L0_bs[i] + L0_se[i] + L0_ew[i] + L0_wt[i]; // 中注 · 四段向量首尾相加，获得末端在基座系的位置

    RotMatToEulerAngle(R06, &(P06[3]));         // 中注 · 从旋转矩阵求三个欧拉角，写入 P06 的后三项

    _outputPose6D.X = P06[0];                   // 中注 · 输出 X，单位米
    _outputPose6D.Y = P06[1];                   // 中注 · 输出 Y，单位米
    _outputPose6D.Z = P06[2];                   // 中注 · 输出 Z，单位米
    _outputPose6D.A = P06[3] * RAD_TO_DEG;      // 中注 · 绕 X 的弧度转成度并写入 A
    _outputPose6D.B = P06[4] * RAD_TO_DEG;      // 中注 · 绕 Y 的弧度转成度并写入 B
    _outputPose6D.C = P06[5] * RAD_TO_DEG;      // 中注 · 绕 Z 的弧度转成度并写入 C
    memcpy(_outputPose6D.R, R06, 9 * sizeof(float)); // 中注 · 同时复制九个旋转矩阵元素，此处未设置 hasR

    return true;                                // 中注 · 正常执行到这里总是返回 true
}                                               // 中注 · 结束第 116 行开启的代码块

bool DOF6Kinematic::SolveIK(const DOF6Kinematic::Pose6D_t &_inputPose6D, const Joint6D_t &_lastJoint6D, // 中注 · 逆解输入末端位姿和参考关节角，参考值用于处理奇异情况
                            DOF6Kinematic::IKSolves_t &_outputSolves) // 中注 · 通过引用写回最多八组关节角及其标志
{                                               // 中注 · 开始第 183 行的代码块
    float qs[2];                                // 中注 · 两种底座角候选
    float qa[2][2];                             // 中注 · 两种肘形，每种需要 J2、J3 两个角
    float qw[2][3];                             // 中注 · 两种腕形，每种需要 J4、J5、J6 三个角
    float cosqs, sinqs;                         // 中注 · 底座方向的三角函数缓存
    float cosqa[2], sinqa[2];                   // 中注 · 肩肘两轴的三角函数缓存
    float cosqw, sinqw;                         // 中注 · 手腕角度的三角函数缓存
    float P06[6];                               // 中注 · 目标位置与三个姿态角的临时数组
    float R06[9];                               // 中注 · 期望的末端姿态矩阵
    float P0_w[3];                              // 中注 · 腕心在基座坐标系中的位置
    float P1_w[3];                              // 中注 · 腕心在第一关节坐标系中的位置
    float L0_wt[3];                             // 中注 · 腕到末端的向量，已按目标姿态旋转
    float L1_sw[3];                             // 中注 · 在第一坐标系中从肩指向腕心
    float R10[9];                               // 中注 · 将基座系分量转入第一关节坐标系
    float R31[9];                               // 中注 · 将第一关节坐标系分量转到第三坐标系
    float R30[9];                               // 中注 · 将基座系分量转到第三坐标系
    float R36[9];                               // 中注 · 去掉前三轴影响后需要手腕实现的旋转
    float l_sw_2, l_sw, atan_a, acos_a, acos_e; // 中注 · 肩腕距离平方、距离、连线方向和两个三角形内角

    int ind_arm, ind_elbow, ind_wrist;          // 中注 · 三重循环分别选择底座、肘部、手腕构型
    int i;                                      // 中注 · 复用的数组下标

    if (0 == l_ew)                              // 中注 · 首次求逆解时才补全固定几何量
    {                                           // 中注 · 开始第 206 行的代码块
        l_ew = sqrtf(l_ew_2);                   // 中注 · 肘腕距离等于前臂长度和肘偏距的平方和开方
        atan_e = atanf(armConfig.D_ELBOW / armConfig.L_FOREARM); // 中注 · 由偏距和前臂长度算出角补偿
    }                                           // 中注 · 结束第 207 行开启的代码块

    P06[0] = _inputPose6D.X / 1000.0f;          // 中注 · 目标 X 从毫米转成米
    P06[1] = _inputPose6D.Y / 1000.0f;          // 中注 · 目标 Y 从毫米转成米
    P06[2] = _inputPose6D.Z / 1000.0f;          // 中注 · 目标 Z 从毫米转成米
    if (!_inputPose6D.hasR)                     // 中注 · 调用者没有提供有效的旋转矩阵时
    {                                           // 中注 · 开始第 215 行的代码块
        P06[3] = _inputPose6D.A / RAD_TO_DEG;   // 中注 · A 从度转成弧度
        P06[4] = _inputPose6D.B / RAD_TO_DEG;   // 中注 · B 从度转成弧度
        P06[5] = _inputPose6D.C / RAD_TO_DEG;   // 中注 · C 从度转成弧度
        EulerAngleToRotMat(&(P06[3]), R06);     // 中注 · 用三个角构造末端姿态矩阵
    } else                                      // 中注 · 若调用者已提供矩阵
    {                                           // 中注 · 开始第 221 行的代码块
        memcpy(R06, _inputPose6D.R, 9 * sizeof(float)); // 中注 · 直接复制矩阵，跳过欧拉角转换
    }                                           // 中注 · 结束第 222 行开启的代码块
    for (i = 0; i < 2; i++)                     // 中注 · 用参考值初始化两组候选，注意此处没有做度到弧度的转换
    {                                           // 中注 · 开始第 225 行的代码块
        qs[i] = _lastJoint6D.a[0];              // 中注 · 用参考 J1 初始化两种候选中对应的分量
        qa[i][0] = _lastJoint6D.a[1];           // 中注 · 用参考 J2 初始化两种候选中对应的分量
        qa[i][1] = _lastJoint6D.a[2];           // 中注 · 用参考 J3 初始化两种候选中对应的分量
        qw[i][0] = _lastJoint6D.a[3];           // 中注 · 用参考 J4 初始化两种候选中对应的分量
        qw[i][1] = _lastJoint6D.a[4];           // 中注 · 用参考 J5 初始化两种候选中对应的分量
        qw[i][2] = _lastJoint6D.a[5];           // 中注 · 用参考 J6 初始化两种候选中对应的分量
    }                                           // 中注 · 结束第 226 行开启的代码块
    MatMultiply(R06, L6_wrist, L0_wt, 3, 3, 1); // 中注 · 将工具长度沿目标姿态旋转到基座系
    for (i = 0; i < 3; i++)                     // 中注 · 逐坐标计算腕心
    {                                           // 中注 · 开始第 235 行的代码块
        P0_w[i] = P06[i] - L0_wt[i];            // 中注 · 从目标点减去工具偏移，得到腕心
    }                                           // 中注 · 结束第 236 行开启的代码块
    if (sqrt(P0_w[0] * P0_w[0] + P0_w[1] * P0_w[1]) <= 0.000001) // 中注 · 腕心在水平面上的投影接近原点时，底座方向不唯一
    {                                           // 中注 · 开始第 239 行的代码块
        qs[0] = _lastJoint6D.a[0];              // 中注 · 第一种底座解沿用参考 J1
        qs[1] = _lastJoint6D.a[0];              // 中注 · 第二种也沿用相同的值
        for (i = 0; i < 4; i++)                 // 中注 · 每个底座方向都对应四种肘腕组合
        {                                       // 中注 · 开始第 243 行的代码块
            _outputSolves.solFlag[0 + i][0] = -1; // 中注 · 前四组标记底座奇异，代码写入 −1
            _outputSolves.solFlag[4 + i][0] = -1; // 中注 · 后四组也标记为奇异
        }                                       // 中注 · 结束第 244 行开启的代码块
    } else                                      // 中注 · 腕心偏离基座轴时可确定两个底座方向
    {                                           // 中注 · 开始第 248 行的代码块
        qs[0] = atan2f(P0_w[1], P0_w[0]);       // 中注 · 计算朝向腕心水平投影的角度
        qs[1] = atan2f(-P0_w[1], -P0_w[0]);     // 中注 · 同时反转两个分量得到相反方向的底座角
        for (i = 0; i < 4; i++)                 // 中注 · 逐个标记连带的四组构型
        {                                       // 中注 · 开始第 252 行的代码块
            _outputSolves.solFlag[0 + i][0] = 1; // 中注 · 第一组底座方向有确定解
            _outputSolves.solFlag[4 + i][0] = 1; // 中注 · 第二组底座方向也有确定解
        }                                       // 中注 · 结束第 253 行开启的代码块
    }                                           // 中注 · 结束第 249 行开启的代码块
    for (ind_arm = 0; ind_arm < 2; ind_arm++)   // 中注 · 对两种底座朝向分别求肘和腕
    {                                           // 中注 · 开始第 258 行的代码块
        cosqs = cosf(qs[ind_arm] + DH_matrix[0][0]); // 中注 · 叠加第一关节 DH 偏置后求余弦
        sinqs = sinf(qs[ind_arm] + DH_matrix[0][0]); // 中注 · 同一角的正弦

        R10[0] = cosqs;                         // 中注 · 基座系转换到第一关节系的旋转，输入 X 分量对输出 X 分量的系数
        R10[1] = sinqs;                         // 中注 · 基座系转换到第一关节系的旋转，输入 Y 分量对输出 X 分量的系数
        R10[2] = 0.0f;                          // 中注 · 基座系转换到第一关节系的旋转，输入 Z 分量对输出 X 分量的系数
        R10[3] = 0.0f;                          // 中注 · 基座系转换到第一关节系的旋转，输入 X 分量对输出 Y 分量的系数
        R10[4] = 0.0f;                          // 中注 · 基座系转换到第一关节系的旋转，输入 Y 分量对输出 Y 分量的系数
        R10[5] = -1.0f;                         // 中注 · 基座系转换到第一关节系的旋转，输入 Z 分量对输出 Y 分量的系数
        R10[6] = -sinqs;                        // 中注 · 基座系转换到第一关节系的旋转，输入 X 分量对输出 Z 分量的系数
        R10[7] = cosqs;                         // 中注 · 基座系转换到第一关节系的旋转，输入 Y 分量对输出 Z 分量的系数
        R10[8] = 0.0f;                          // 中注 · 基座系转换到第一关节系的旋转，输入 Z 分量对输出 Z 分量的系数

        MatMultiply(R10, P0_w, P1_w, 3, 3, 1);  // 中注 · 把腕心旋转到第一坐标系，方便在平面内计算
        for (i = 0; i < 3; i++)                 // 中注 · 遍历三个坐标分量
        {                                       // 中注 · 开始第 274 行的代码块
            L1_sw[i] = P1_w[i] - L1_base[i];    // 中注 · 减去肩点位置，得到肩指向腕心的向量
        }                                       // 中注 · 结束第 275 行开启的代码块
        l_sw_2 = L1_sw[0] * L1_sw[0] + L1_sw[1] * L1_sw[1]; // 中注 · 取局部 X、Y 分量平方和求平面距离平方
        l_sw = sqrtf(l_sw_2);                   // 中注 · 开方得到肩腕距离

        if (fabs(l_se + l_ew - l_sw) <= 0.000001) // 中注 · 判断肩腕距离是否接近两段长度之和，即几乎伸直
        {                                       // 中注 · 开始第 281 行的代码块
            qa[0][0] = atan2f(L1_sw[1], L1_sw[0]); // 中注 · 以肩腕连线方向作为第一组的肩角
            qa[1][0] = qa[0][0];                // 中注 · 伸直时两种肘形重合
            qa[0][1] = 0.0f;                    // 中注 · 第一种肘角置零
            qa[1][1] = 0.0f;                    // 中注 · 第二种肘角同样置零
            if (l_sw > l_se + l_ew)             // 中注 · 检查微小误差是否已经越过最远可达距离
            {                                   // 中注 · 开始第 287 行的代码块
                for (i = 0; i < 2; i++)         // 中注 · 遍历两种腕形
                {                               // 中注 · 开始第 289 行的代码块
                    _outputSolves.solFlag[4 * ind_arm + 0 + i][1] = 0; // 中注 · 第一肘形标为不可达
                    _outputSolves.solFlag[4 * ind_arm + 2 + i][1] = 0; // 中注 · 第二肘形也标为不可达
                }                               // 中注 · 结束第 290 行开启的代码块
            } else                              // 中注 · 在伸直边界内
            {                                   // 中注 · 开始第 294 行的代码块
                for (i = 0; i < 2; i++)         // 中注 · 分别处理两种腕形
                {                               // 中注 · 开始第 296 行的代码块
                    _outputSolves.solFlag[4 * ind_arm + 0 + i][1] = 1; // 中注 · 标记第一种臂部解可用
                    _outputSolves.solFlag[4 * ind_arm + 2 + i][1] = 1; // 中注 · 标记第二种臂部解可用
                }                               // 中注 · 结束第 297 行开启的代码块
            }                                   // 中注 · 结束第 295 行开启的代码块
        } else if (fabs(l_sw - fabs(l_se - l_ew)) <= 0.000001) // 中注 · 若肩腕距离接近两段长度之差，则手臂几乎折叠
        {                                       // 中注 · 开始第 302 行的代码块
            qa[0][0] = atan2f(L1_sw[1], L1_sw[0]); // 中注 · 算出肩腕连线方向角
            qa[1][0] = qa[0][0];                // 中注 · 两个候选共用这一肩角
            if (0 == ind_arm)                   // 中注 · 按底座方向决定正负角的排列顺序
            {                                   // 中注 · 开始第 306 行的代码块
                qa[0][1] = (float) M_PI;        // 中注 · 第一组肘角取正 π
                qa[1][1] = -(float) M_PI;       // 中注 · 第二组取负 π
            } else                              // 中注 · 底座反向时交换顺序
            {                                   // 中注 · 开始第 310 行的代码块
                qa[0][1] = -(float) M_PI;       // 中注 · 第一组取负 π
                qa[1][1] = (float) M_PI;        // 中注 · 第二组取正 π
            }                                   // 中注 · 结束第 311 行开启的代码块
            if (l_sw < fabs(l_se - l_ew))       // 中注 · 判断是否比理论最短距离还短
            {                                   // 中注 · 开始第 315 行的代码块
                for (i = 0; i < 2; i++)         // 中注 · 检查两个腕部分支
                {                               // 中注 · 开始第 317 行的代码块
                    _outputSolves.solFlag[4 * ind_arm + 0 + i][1] = 0; // 中注 · 第一种肘形超出内边界
                    _outputSolves.solFlag[4 * ind_arm + 2 + i][1] = 0; // 中注 · 第二种也超出内边界
                }                               // 中注 · 结束第 318 行开启的代码块
            } else                              // 中注 · 当前点处于折叠边界内
            {                                   // 中注 · 开始第 322 行的代码块
                for (i = 0; i < 2; i++)         // 中注 · 遍历两个腕形
                {                               // 中注 · 开始第 324 行的代码块
                    _outputSolves.solFlag[4 * ind_arm + 0 + i][1] = 1; // 中注 · 第一肘形标为可用
                    _outputSolves.solFlag[4 * ind_arm + 2 + i][1] = 1; // 中注 · 第二肘形标为可用
                }                               // 中注 · 结束第 325 行开启的代码块
            }                                   // 中注 · 结束第 323 行开启的代码块
        } else                                  // 中注 · 其余情形套用余弦定理，远超边界的点也可能进入这里
        {                                       // 中注 · 开始第 330 行的代码块
            atan_a = atan2f(L1_sw[1], L1_sw[0]); // 中注 · 由两坐标分量确定肩腕连线方向
            acos_a = 0.5f * (l_se_2 + l_sw_2 - l_ew_2) / (l_se * l_sw); // 中注 · 用余弦定理求肩点内角的余弦，肩腕距离为零时分母需留意
            if (acos_a >= 1.0f) acos_a = 0.0f;  // 中注 · 余弦不小于 1 时直接把角设为零
            else if (acos_a <= -1.0f) acos_a = (float) M_PI; // 中注 · 余弦不大于 −1 时直接把角设为 π
            else acos_a = acosf(acos_a);        // 中注 · 其余情况用反余弦还原肩点内角
            acos_e = 0.5f * (l_se_2 + l_ew_2 - l_sw_2) / (l_se * l_ew); // 中注 · 用余弦定理求肘点内角的余弦
            if (acos_e >= 1.0f) acos_e = 0.0f;  // 中注 · 同样处理上边界，截断本身不能证明目标可达
            else if (acos_e <= -1.0f) acos_e = (float) M_PI; // 中注 · 处理下边界
            else acos_e = acosf(acos_e);        // 中注 · 得到肘点内角
            if (0 == ind_arm)                   // 中注 · 第一种底座朝向下排列两种肘形
            {                                   // 中注 · 开始第 341 行的代码块
                qa[0][0] = atan_a - acos_a + (float) M_PI_2; // 中注 · 肩腕方向减肩内角，再补偿 J2 的安装角
                qa[0][1] = atan_e - acos_e + (float) M_PI; // 中注 · 由偏距修正角、肘内角和 π 算第一组 J3
                qa[1][0] = atan_a + acos_a + (float) M_PI_2; // 中注 · 改为加肩内角得到另一种 J2
                qa[1][1] = atan_e + acos_e - (float) M_PI; // 中注 · 反向折肘得到第二组 J3

            } else                              // 中注 · 底座反向时交换两组的排列
            {                                   // 中注 · 开始第 348 行的代码块
                qa[0][0] = atan_a + acos_a + (float) M_PI_2; // 中注 · 先使用加肩内角的 J2
                qa[0][1] = atan_e + acos_e - (float) M_PI; // 中注 · 与它配对的 J3
                qa[1][0] = atan_a - acos_a + (float) M_PI_2; // 中注 · 再使用减肩内角的 J2
                qa[1][1] = atan_e - acos_e + (float) M_PI; // 中注 · 配对另一方向的 J3
            }                                   // 中注 · 结束第 349 行开启的代码块
            for (i = 0; i < 2; i++)             // 中注 · 遍历两种腕形
            {                                   // 中注 · 开始第 355 行的代码块
                _outputSolves.solFlag[4 * ind_arm + 0 + i][1] = 1; // 中注 · 记录第一组臂部解为可用，此处未另行检查被截断的余弦
                _outputSolves.solFlag[4 * ind_arm + 2 + i][1] = 1; // 中注 · 第二组臂部解同样标为可用
            }                                   // 中注 · 结束第 356 行开启的代码块
        }                                       // 中注 · 结束第 331 行开启的代码块
        for (ind_elbow = 0; ind_elbow < 2; ind_elbow++) // 中注 · 对每种肘部姿态分解剩余的手腕旋转
        {                                       // 中注 · 开始第 361 行的代码块
            cosqa[0] = cosf(qa[ind_elbow][0] + DH_matrix[1][0]); // 中注 · J2 加角偏置后求余弦
            sinqa[0] = sinf(qa[ind_elbow][0] + DH_matrix[1][0]); // 中注 · J2 加角偏置后求正弦
            cosqa[1] = cosf(qa[ind_elbow][1] + DH_matrix[2][0]); // 中注 · J3 加角偏置后求余弦
            sinqa[1] = sinf(qa[ind_elbow][1] + DH_matrix[2][0]); // 中注 · J3 加角偏置后求正弦

            R31[0] = cosqa[0] * cosqa[1] - sinqa[0] * sinqa[1]; // 中注 · 第一关节系到第三关节系的旋转，输入 X 分量对输出 X 分量的系数，两轴角和的余弦
            R31[1] = cosqa[0] * sinqa[1] + sinqa[0] * cosqa[1]; // 中注 · 第一关节系到第三关节系的旋转，输入 Y 分量对输出 X 分量的系数，两轴角和的正弦
            R31[2] = 0.0f;                      // 中注 · 第一关节系到第三关节系的旋转，输入 Z 分量对输出 X 分量的系数
            R31[3] = 0.0f;                      // 中注 · 第一关节系到第三关节系的旋转，输入 X 分量对输出 Y 分量的系数
            R31[4] = 0.0f;                      // 中注 · 第一关节系到第三关节系的旋转，输入 Y 分量对输出 Y 分量的系数
            R31[5] = 1.0f;                      // 中注 · 第一关节系到第三关节系的旋转，输入 Z 分量对输出 Y 分量的系数，直接取输入 Z
            R31[6] = cosqa[0] * sinqa[1] + sinqa[0] * cosqa[1]; // 中注 · 第一关节系到第三关节系的旋转，输入 X 分量对输出 Z 分量的系数，两轴角和的正弦
            R31[7] = -cosqa[0] * cosqa[1] + sinqa[0] * sinqa[1]; // 中注 · 第一关节系到第三关节系的旋转，输入 Y 分量对输出 Z 分量的系数，角和余弦取负
            R31[8] = 0.0f;                      // 中注 · 第一关节系到第三关节系的旋转，输入 Z 分量对输出 Z 分量的系数

            MatMultiply(R31, R10, R30, 3, 3, 3); // 中注 · 连乘得到基座系到第三坐标系的变换
            MatMultiply(R30, R06, R36, 3, 3, 3); // 中注 · 左乘目标旋转，剥离前三轴的旋转贡献

            if (R36[8] >= 1.0 - 0.000001)       // 中注 · 若 J5 的余弦接近 1，腕部接近伸直
            {                                   // 中注 · 开始第 381 行的代码块
                cosqw = 1.0f;                   // 中注 · 固定为精确的 1 以进入奇异分支
                qw[0][1] = 0.0f;                // 中注 · 第一种 J5 取零
                qw[1][1] = 0.0f;                // 中注 · 第二种也取零
            } else if (R36[8] <= -1.0 + 0.000001) // 中注 · 若余弦接近 −1，腕部接近反折
            {                                   // 中注 · 开始第 386 行的代码块
                cosqw = -1.0f;                  // 中注 · 将余弦固定为 −1
                if (0 == ind_arm)               // 中注 · 按底座方向安排腕形顺序
                {                               // 中注 · 开始第 389 行的代码块
                    qw[0][1] = (float) M_PI;    // 中注 · 第一种 J5 取正 π
                    qw[1][1] = -(float) M_PI;   // 中注 · 第二种取负 π
                } else                          // 中注 · 底座反向时
                {                               // 中注 · 开始第 393 行的代码块
                    qw[0][1] = -(float) M_PI;   // 中注 · 第一种取负 π
                    qw[1][1] = (float) M_PI;    // 中注 · 第二种取正 π
                }                               // 中注 · 结束第 394 行开启的代码块
            } else                              // 中注 · 其余情况可以直接求两种手腕俯仰角
            {                                   // 中注 · 开始第 398 行的代码块
                cosqw = R36[8];                 // 中注 · 取矩阵右下元素作为 J5 的余弦
                if (0 == ind_arm)               // 中注 · 第一种底座方向下
                {                               // 中注 · 开始第 401 行的代码块
                    qw[0][1] = acosf(cosqw);    // 中注 · 第一种腕形用正反余弦角
                    qw[1][1] = -acosf(cosqw);   // 中注 · 第二种用相反数
                } else                          // 中注 · 底座反向时交换顺序
                {                               // 中注 · 开始第 405 行的代码块
                    qw[0][1] = -acosf(cosqw);   // 中注 · 先取负的候选角
                    qw[1][1] = acosf(cosqw);    // 中注 · 再取正的候选角
                }                               // 中注 · 结束第 406 行开启的代码块
            }                                   // 中注 · 结束第 399 行开启的代码块
            if (1.0f == cosqw || -1.0f == cosqw) // 中注 · 腕部奇异时 J4 和 J6 不能独立确定
            {                                   // 中注 · 开始第 411 行的代码块
                if (0 == ind_arm)               // 中注 · 第一种底座方向下先固定 J4
                {                               // 中注 · 开始第 413 行的代码块
                    qw[0][0] = _lastJoint6D.a[3]; // 中注 · 固定参考 J4，让另一个关节承担其余旋转
                    cosqw = cosf(_lastJoint6D.a[3] + DH_matrix[3][0]); // 中注 · 求参考 J4 加固定偏置后的余弦，这里假定输入是弧度
                    sinqw = sinf(_lastJoint6D.a[3] + DH_matrix[3][0]); // 中注 · 求同一个角的正弦
                    qw[0][2] = atan2f(cosqw * R36[3] - sinqw * R36[0], cosqw * R36[0] + sinqw * R36[3]); // 中注 · 消去已固定的 J4 旋转，用 atan2 得到 J6
                    qw[1][2] = _lastJoint6D.a[5]; // 中注 · 固定参考 J6，让另一个关节承担其余旋转
                    cosqw = cosf(_lastJoint6D.a[5] + DH_matrix[5][0]); // 中注 · 求参考 J6 加固定偏置后的余弦，这里假定输入是弧度
                    sinqw = sinf(_lastJoint6D.a[5] + DH_matrix[5][0]); // 中注 · 求同一个角的正弦
                    qw[1][0] = atan2f(cosqw * R36[3] - sinqw * R36[0], cosqw * R36[0] + sinqw * R36[3]); // 中注 · 消去已固定的 J6 旋转，用 atan2 得到 J4
                } else                          // 中注 · 底座反向时将两种固定方式调换
                {                               // 中注 · 开始第 423 行的代码块
                    qw[0][2] = _lastJoint6D.a[5]; // 中注 · 固定参考 J6，让另一个关节承担其余旋转
                    cosqw = cosf(_lastJoint6D.a[5] + DH_matrix[5][0]); // 中注 · 求参考 J6 加固定偏置后的余弦，这里假定输入是弧度
                    sinqw = sinf(_lastJoint6D.a[5] + DH_matrix[5][0]); // 中注 · 求同一个角的正弦
                    qw[0][0] = atan2f(cosqw * R36[3] - sinqw * R36[0], cosqw * R36[0] + sinqw * R36[3]); // 中注 · 消去已固定的 J6 旋转，用 atan2 得到 J4
                    qw[1][0] = _lastJoint6D.a[3]; // 中注 · 固定参考 J4，让另一个关节承担其余旋转
                    cosqw = cosf(_lastJoint6D.a[3] + DH_matrix[3][0]); // 中注 · 求参考 J4 加固定偏置后的余弦，这里假定输入是弧度
                    sinqw = sinf(_lastJoint6D.a[3] + DH_matrix[3][0]); // 中注 · 求同一个角的正弦
                    qw[1][2] = atan2f(cosqw * R36[3] - sinqw * R36[0], cosqw * R36[0] + sinqw * R36[3]); // 中注 · 消去已固定的 J4 旋转，用 atan2 得到 J6
                }                               // 中注 · 结束第 424 行开启的代码块
                _outputSolves.solFlag[4 * ind_arm + 2 * ind_elbow + 0][2] = -1; // 中注 · 第一腕形的第三列标记为奇异
                _outputSolves.solFlag[4 * ind_arm + 2 * ind_elbow + 1][2] = -1; // 中注 · 第二腕形同样标记为奇异
            } else                              // 中注 · 非奇异时直接从 R36 取角
            {                                   // 中注 · 开始第 436 行的代码块
                if (0 == ind_arm)               // 中注 · 根据底座分支排列两个腕部解
                {                               // 中注 · 开始第 438 行的代码块
                    qw[0][0] = atan2f(R36[5], R36[2]); // 中注 · 用第三列分量解第一组 J4
                    qw[1][0] = atan2f(-R36[5], -R36[2]); // 中注 · 分量反号得到另一组 J4
                    qw[0][2] = atan2f(R36[7], -R36[6]); // 中注 · 从第三行解第一组 J6
                    qw[1][2] = atan2f(-R36[7], R36[6]); // 中注 · 改变符号得到另一组 J6
                } else                          // 中注 · 底座反向时交换腕形顺序
                {                               // 中注 · 开始第 444 行的代码块
                    qw[0][0] = atan2f(-R36[5], -R36[2]); // 中注 · 先计算反号分支的 J4
                    qw[1][0] = atan2f(R36[5], R36[2]); // 中注 · 再计算普通分支的 J4
                    qw[0][2] = atan2f(-R36[7], R36[6]); // 中注 · 求对应第一组 J6
                    qw[1][2] = atan2f(R36[7], -R36[6]); // 中注 · 求对应第二组 J6
                }                               // 中注 · 结束第 445 行开启的代码块
                _outputSolves.solFlag[4 * ind_arm + 2 * ind_elbow + 0][2] = 1; // 中注 · 第一腕形的第三列标记为正常
                _outputSolves.solFlag[4 * ind_arm + 2 * ind_elbow + 1][2] = 1; // 中注 · 第二腕形也标记为正常
            }                                   // 中注 · 结束第 437 行开启的代码块
            for (ind_wrist = 0; ind_wrist < 2; ind_wrist++) // 中注 · 逐一写入腕部解，数组下标按底座×4 加肘形×2 加腕形计算
            {                                   // 中注 · 开始第 454 行的代码块
                if (qs[ind_arm] > (float) M_PI) // 中注 · 判断角度是否超过正 π
                    _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[0] = // 中注 · 准备写入本构型的 J1
                        qs[ind_arm] - (float) M_PI; // 中注 · 原式减 π，只移半圈，不能当作通常的 2π 等价角转换
                else if (qs[ind_arm] < -(float) M_PI) // 中注 · 判断是否小于负 π
                    _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[0] = // 中注 · 定位本构型中 J1 的存储位置
                        qs[ind_arm] + (float) M_PI; // 中注 · 原式加 π，同样只移半圈
                else                            // 中注 · 若原角在正负 π 范围内
                    _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[0] = qs[ind_arm]; // 中注 · 直接保存 J1 的候选弧度值

                for (i = 0; i < 2; i++)         // 中注 · 遍历 J2 和 J3 两个臂部角
                {                               // 中注 · 开始第 465 行的代码块
                    if (qa[ind_elbow][i] > (float) M_PI) // 中注 · 判断角度是否超过正 π
                        _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[1 + i] = // 中注 · 准备写入本构型的 J2 或 J3
                            qa[ind_elbow][i] - (float) M_PI; // 中注 · 原式减 π，只移半圈，不能当作通常的 2π 等价角转换
                    else if (qa[ind_elbow][i] < -(float) M_PI) // 中注 · 判断是否小于负 π
                        _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[1 + i] = // 中注 · 定位本构型中 J2 或 J3 的存储位置
                            qa[ind_elbow][i] + (float) M_PI; // 中注 · 原式加 π，同样只移半圈
                    else                        // 中注 · 若原角在正负 π 范围内
                        _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[1 + i] = // 中注 · 直接保存 J2 或 J3 的候选弧度值
                            qa[ind_elbow][i];   // 中注 · 使用当前肘形的相应臂部角
                }                               // 中注 · 结束第 466 行开启的代码块

                for (i = 0; i < 3; i++)         // 中注 · 遍历 J4、J5 和 J6 三个腕部角
                {                               // 中注 · 开始第 478 行的代码块
                    if (qw[ind_wrist][i] > (float) M_PI) // 中注 · 判断角度是否超过正 π
                        _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[3 + i] = // 中注 · 准备写入本构型的 J4、J5 或 J6
                            qw[ind_wrist][i] - (float) M_PI; // 中注 · 原式减 π，只移半圈，不能当作通常的 2π 等价角转换
                    else if (qw[ind_wrist][i] < -(float) M_PI) // 中注 · 判断是否小于负 π
                        _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[3 + i] = // 中注 · 定位本构型中 J4、J5 或 J6 的存储位置
                            qw[ind_wrist][i] + (float) M_PI; // 中注 · 原式加 π，同样只移半圈
                    else                        // 中注 · 若原角在正负 π 范围内
                        _outputSolves.config[4 * ind_arm + 2 * ind_elbow + ind_wrist].a[3 + i] = // 中注 · 直接保存 J4、J5 或 J6 的候选弧度值
                            qw[ind_wrist][i];   // 中注 · 使用当前腕形的相应腕部角
                }                               // 中注 · 结束第 479 行开启的代码块
            }                                   // 中注 · 结束第 455 行开启的代码块
        }                                       // 中注 · 结束第 362 行开启的代码块
    }                                           // 中注 · 结束第 259 行开启的代码块

    for (i = 0; i < 8; i++)                     // 中注 · 遍历已写入的八种构型
        for (float &j: _outputSolves.config[i].a) // 中注 · 引用当前构型里的每一个关节角
            j *= RAD_TO_DEG;                    // 中注 · 将弧度原地换算成度

    return true;                                // 中注 · 总是返回 true，具体构型仍需检查标志、限位和可达性
}                                               // 中注 · 结束第 184 行开启的代码块

DOF6Kinematic::Joint6D_t                        // 中注 · 声明下面的减法返回一组六轴角差
operator-(const DOF6Kinematic::Joint6D_t &_joints1, const DOF6Kinematic::Joint6D_t &_joints2) // 中注 · 重载减号，让两组关节角能直接相减
{                                               // 中注 · 开始第 502 行的代码块
    DOF6Kinematic::Joint6D_t tmp{};             // 中注 · 为差值创建临时关节数组
    for (int i = 0; i < 6; i++)                 // 中注 · 遍历 J1 到 J6
        tmp.a[i] = _joints1.a[i] - _joints2.a[i]; // 中注 · 逐项用第一组减去第二组

    return tmp;                                 // 中注 · 返回六个带符号的差值
}                                               // 中注 · 结束第 503 行开启的代码块
