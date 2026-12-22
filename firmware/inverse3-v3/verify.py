"""对照本地参考文件与从源码独立构建的 BIN。只读文件，不使用设备。"""
import argparse  # 接收两个本地文件路径
import hashlib  # 按完整文件计算 SHA-256
from pathlib import Path  # 兼容含空格的文件名
import struct  # 从原始字节提取小端浮点数

EXPECTED = "488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db"  # 固定经济款 v3
parser = argparse.ArgumentParser(description=__doc__)  # 定义命令行说明
parser.add_argument("reference", type=Path, help="留存的经济款 BIN")  # 先传已知参考文件
parser.add_argument("candidate", type=Path, help="CMake 从源码生成的 BIN")  # 再传本次构建结果
args = parser.parse_args()  # 读取调用参数
if args.reference.samefile(args.candidate):  # 避免误用同一文件
    parser.error("请选择两个独立的文件")
ref = args.reference.read_bytes()  # 参考镜像
built = args.candidate.read_bytes()  # 从工程单独编译的镜像
for label, data in (("参考", ref), ("重建", built)):  # 分别打印文件身份
    print(label, len(data), hashlib.sha256(data).hexdigest())  # 同时显示长度与摘要
if hashlib.sha256(ref).hexdigest() != EXPECTED:  # 不按文件名猜测版本
    parser.error("参考文件与经济款 inverse3_v3 的指纹不符，停止解析固定偏移")
for addr in (0x117F4, 0x117FC, 0x11800, 0x11820):  # 低档加速度、默认速度、J2 初值和下限
    print(f"参考 0x{addr:X} = {struct.unpack_from('<f', ref, addr)[0]:g}")  # 读取一个浮点数
dims = struct.unpack_from("<6f", ref, 0x11840)[::-1]  # 常量池顺序与浮点传参顺序相反
print("参考几何尺寸 mm", [round(v * 1000, 4) for v in dims])  # 从米转换到毫米
if ref != built:  # 直接比较全部原始字节
    diffs = [i for i, (x, y) in enumerate(zip(ref, built)) if x != y]  # 记录重叠区不同的文件偏移
    first = diffs[0] if diffs else min(len(ref), len(built))  # 短文件是长文件前缀时首差在尾部
    print(f"首个差异 0x{first:X}，重叠区不同字节 {len(diffs)}，长度差 {len(built)-len(ref)}")  # 给出核对起点
    raise SystemExit(1)  # 用非零退出码表示不完全一致
print("两份 BIN 的全部字节一致。")  # 比较只涉及镜像，不推断实物或原作者源码

