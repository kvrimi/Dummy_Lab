// 从 main() 开始。此文件模拟主控读数，标准输出只显示在本机终端。
#include "feedback.hpp"
#include "forward.hpp"
#include <cassert>
#include <iomanip>
#include <iostream>
#include <string_view>

// 制作一个纯内存测试样本，不发送任何字节。
Frame sample(unsigned node, float turns) {
    Frame input{static_cast<std::uint16_t>((node<<7)|0x23),{},5};
    std::memcpy(input.bytes.data(), &turns, sizeof turns);
    return input;
}

void print_values(const Six& values) {
    std::cout << "ok" << std::fixed << std::setprecision(2);
    for (float v:values) std::cout << ' ' << v;
    std::cout << '\n';
}

// 仅模拟两条查询的语义。实际固件的搜索、缓冲、换行和通信线程另有实现。
void query(const Robot& robot, std::string_view name) {
    if (name=="#GETJPOS") print_values(robot.current);           // 0x14066 直接读角度
    if (name=="#GETLPOS") print_values(fk::solve(robot.current)); // 0x141DC 同一组角求正解
}

int main() {
    Robot robot;
    std::cout << "1  Startup cache\n";
    query(robot,"#GETJPOS");

    // 模拟只有一块驱动回包。-0.59 是历史读数，圈数为反推示例。
    std::cout << "2  Only J1 has supplied feedback\n";
    const bool accepted = robot.receive(sample(1, -0.59f*50/360));
    assert(accepted && robot.seen[0] && !robot.seen[1]);
    query(robot,"#GETJPOS");
    query(robot,"#GETLPOS");
    std::cout << "   seen (lesson only): ";
    for (bool b:robot.seen) std::cout << b;
    std::cout << '\n';

    // 仿真比较同一输入在两个关节上的换算符号。这里的输入只存在于 RAM。
    std::cout << "3  J3 and J5 both report -0.25 turns\n";
    robot.receive(sample(3, -0.25f));
    robot.receive(sample(5, -0.25f));
    assert(std::abs(robot.current[2]-178.2f)<0.0001f);
    assert(std::abs(robot.current[4]-1.8f)<0.0001f);
    query(robot,"#GETJPOS");
    query(robot,"#GETLPOS");

    // 历史反馈只作为计算输入，未用作目标。J2 和 J3 均超过配置范围。
    const Six historic{0.30f,-78.31f,180.12f,1.46f,-1.55f,1.56f};
    const Six observed{78.69f,0.36f,179.39f,163.83f,79.31f,163.81f};
    const Six calculated=fk::solve(historic);
    std::cout << "4  Historic frame: calculated, then observed\n";
    print_values(calculated);
    print_values(observed);
    for (unsigned i=0;i<6;++i)
        assert(std::abs(calculated[i]-observed[i])<0.03f);
    std::cout << "PASS  All examples are offline.\n";
}

