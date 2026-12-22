#pragma once
#include "feedback.hpp"

// 学习版正解。为便于读数，所有长度直接用 mm，矩阵运算改用 double。
// BIN 0x11796 至 0x117B0 以米传参，0x12430 调用计算并将位置换为 mm。
// 用同系 6dof_kinematic.cpp 的旋转与向量累加法解释，未逐条移植数学库。
namespace fk {
using Vec = std::array<double,3>;
using Mat = std::array<Vec,3>;
inline constexpr double rad = 3.14159265358979323846 / 180.0;

// A 先描述上游坐标系的方向，B 描述下游相对上游的方向。
inline Mat multiply(const Mat& A, const Mat& B) {
    Mat C{};
    for (unsigned i=0;i<3;++i)
        for (unsigned j=0;j<3;++j)
            for (unsigned k=0;k<3;++k)
                C[i][j] += A[i][k]*B[k][j];
    return C;
}

// 每行先绕 z 转 theta，再绕局部 x 转 alpha。
inline Mat rotation(double theta, double alpha) {
    double c=std::cos(theta), s=std::sin(theta);
    double a=std::cos(alpha), b=std::sin(alpha);
    return {{{c,-s*a,s*b}, {s,c*a,-c*b}, {0,b,a}}};
}

inline Six solve(const Six& q) {
    constexpr double offsets[6] = {0,-90,90,0,0,0};
    constexpr double twists[6]  = {-90,0,90,-90,90,0};
    // 每个向量在该行旋转完成后的局部坐标系中表达。
    // 这组长度和向量可在 0xFE28 的构造逻辑中对照。
    constexpr Vec arm[6] = {
        {35,-134,0}, {146,0,0}, {-52,0,117}, {0,0,0}, {0,0,0}, {0,0,62.5}
    };
    Mat R{{{1,0,0},{0,1,0},{0,0,1}}};
    Vec p{};
    for (unsigned i=0; i<6; ++i) {
        R=multiply(R, rotation((q[i]+offsets[i])*rad, twists[i]*rad));
        // 第三处建议断点。单步观察每段向量投影到基座坐标系后的位置。
        for (unsigned row=0;row<3;++row)
            for (unsigned col=0;col<3;++col)
                p[row]+=R[row][col]*arm[i][col];
    }

    // 按参考实现将 R = Rz(rz) Ry(ry) Rx(rx) 分解为三个角。
    // 近奇异时固定 rz = 0，只是选择一种表达，并不表示机械轴角度为零。
    double rx,ry,rz;
    if (std::abs(R[2][0])>=0.9999) {
        const double sign = R[2][0]<0 ? 1 : -1;
        rx = sign*std::atan2(R[0][1],R[1][1]);
        ry = sign*90*rad;
        rz = 0;
    } else {
        rx = std::atan2(R[2][1],R[2][2]);
        ry = std::atan2(-R[2][0],std::hypot(R[0][0],R[1][0]));
        rz = std::atan2(R[1][0],R[0][0]);
    }
    return {float(p[0]),float(p[1]),float(p[2]),float(rx/rad),float(ry/rad),float(rz/rad)};
}
} // namespace fk

