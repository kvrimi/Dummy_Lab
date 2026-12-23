"""Summarize original COM4 and rimi raw CSVs without loading Qt or serial."""
import csv
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "studio" / "HGLStudio-Qt"))
from economic import INIT, LIMITS

AXES = [f"J{i}_deg" for i in range(1, 7)]


def review(path):
    counts = [Counter() for _ in AXES]
    outside = Counter()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if any(fields.count(axis) != 1 for axis in AXES):
            raise ValueError(f"{path} 需要 J1_deg 到 J6_deg 六列原始角度")
        for row in reader:
            bad = []
            for axis, values, (lo, hi) in zip(AXES, counts, LIMITS):
                value = Decimal(row[axis])
                if not value.is_finite():
                    raise ValueError(f"{path} 第 {reader.line_num} 行 {axis} 非有限值")
                values[value] += 1
                if not lo <= value <= hi:
                    bad.append(axis.removesuffix("_deg"))
            outside[tuple(bad)] += 1
    if not outside:
        raise ValueError(f"{path} 缺少采样")
    print(f"{path.name}  {outside.total()} 帧")
    for axis, values, ref, (lo, hi) in zip(AXES, counts, INIT, LIMITS):
        low, high = min(values), max(values)
        n = sum(count for x, count in values.items() if not lo <= x <= hi)
        print(f"  {axis}  {low} … {high}°  峰峰值 {high-low}°  "
              f"相对启动参考 {low-ref:+} … {high-ref:+}°  越界 {n} 帧")
        if len(values) == 2:
            print("    " + "，".join(f"{x}° × {values[x]}" for x in sorted(values)))
    return outside


if __name__ == "__main__":
    paths = [Path(arg) for arg in sys.argv[1:]] or sorted(
        (ROOT / "research_timeline" / "2026-12-17_COM4实机调试").glob("COM4_*.csv"))
    if not paths:
        raise SystemExit("未找到 COM4 记录")
    totals = Counter()
    for path in paths:
        totals.update(review(path))
    print(f"共 {len(paths)} 份，{totals.total()} 帧")
    for axes, n in totals.items():
        print("、".join(axes) + " 越界" if axes else "范围内", n, "帧")
