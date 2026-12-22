#pragma once
// 经济款主控的反馈路径，按 BIN 行为重写的教学模型。
// 0x 开头的位置均为指定 BIN 的文件偏移。变量名由教学版自拟。
// 只有内存中的模拟数据，没有 USB、CAN 设备或电机控制接口。

#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

using Six = std::array<float, 6>;
struct Axis {
    float initial;      // 控制器的初始关节角，单位为度
    bool inverse;       // 是否将相对角取负
    unsigned ratio;     // 主控换算参数，尚未独立测量机械传动比
    float low, high;    // 参考范围。读取反馈时不能把越界值偷偷截掉
};

// 0x11558 初始化，0x1169A 起构造六个电机对象，0xF95C 写入电机字段。
// 这里集中放在一张表中，原固件将初值和电机对象分开保存。
inline constexpr std::array<Axis,6> config{{
    {  0, false, 50, -170, 170},  // J1
    {-75, true,  50,  -75,  90},  // J2
    {180, false, 50,   35, 180},  // J3
    {  0, true,  50, -180, 180},  // J4
    {  0, true,  50, -120, 120},  // J5
    {  0, false,  1, -720, 720}   // J6
}};

// 第一处建议断点。对应 0xFD4C 至 0xFD70。
// 例：J3 的反馈为 -0.25 圈，相对角就是 -1.8°。此处还没有加 180°。
inline float relative_degrees(const Axis& axis, float turns) {
    float degrees = turns / static_cast<float>(axis.ratio) * 360.0f;
    return axis.inverse ? -degrees : degrees;
}

// 模拟已经收到的 CAN 标准帧。此例只解释位置反馈。
// 学习程序和目标 STM32 都采用小端 IEEE 754 单精度浮点表示。
static_assert(sizeof(float)==4 && std::numeric_limits<float>::is_iec559);
struct Frame {
    std::uint16_t id;
    std::array<std::uint8_t,8> bytes;
    unsigned length;
};

struct Robot {
    Six relative{};                    // 各轴最近一次相对角，构造时为零
    Six current{};                     // 主控维护的关节缓存
    std::array<bool,6> finished{};     // 第 5 字节语义参照同系源码
    std::array<bool,6> seen{};         // 教学版增加。只表示本次演示曾收到，不能判断在线

    Robot() { refresh(); }

    // 0x11FEC 至 0x120E8。原代码还更新状态位，这里仅保留关节值。
    void refresh() {
        for (unsigned i=0; i<6; ++i)
            current[i] = relative[i] + config[i].initial;
    }

    // 第二处建议断点。0x14628 拆 ID，0x1465A 取位置和状态。
    // 长度、节点和有限数检查为教学版主动加入，无意推断原程序的全部校验。
    bool receive(const Frame& frame) {
        const unsigned node = frame.id >> 7;
        const unsigned kind = frame.id & 0x7F;
        if (kind!=0x23 || node<1 || node>6 || frame.length<5 || frame.length>8)
            return false;

        float turns;
        std::memcpy(&turns, frame.bytes.data(), sizeof turns);
        if (!std::isfinite(turns)) return false;

        const unsigned i = node - 1;    // CAN 节点从 1 开始，数组从 0 开始
        relative[i] = relative_degrees(config[i], turns);
        finished[i] = frame.bytes[4] != 0;
        seen[i] = true;
        refresh();                      // 只有一轴变了，其余五轴仍有数值
        return true;
    }
};

