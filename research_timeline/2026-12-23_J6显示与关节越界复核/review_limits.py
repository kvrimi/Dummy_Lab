"""Offline review of exported joint readings. No port discovery or live connection."""
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "studio" / "HGLStudio-Qt"))
from economic import LIMITS, axis_state, limit_excess
from main import load_csv


def review(path):
    frames = load_csv(path, diagnostic=True)
    outside = [0] * 6
    critical = [0] * 6
    affected = 0
    lows = [float("inf")] * 6
    highs = [float("-inf")] * 6
    for _, q in frames:
        bad = False
        for i, x in enumerate(q):
            lows[i] = min(lows[i], x)
            highs[i] = max(highs[i], x)
            state = axis_state(i, x)
            if state == "越界":
                outside[i] += 1
                bad = True
            elif state == "临界":
                critical[i] += 1
        affected += bad
    print(f"{path.name}   {affected}/{len(frames)} 帧越界")
    for i, (lo, hi) in enumerate(LIMITS):
        notes = [limit_excess(i, x) for x in sorted({lows[i], highs[i]})
                 if (x == lows[i] and x < lo) or (x == highs[i] and x > hi)]
        print(f"  J{i+1}  {lows[i]:.2f}° … {highs[i]:.2f}°  "
              f"越界 {outside[i]} 帧  临界 {critical[i]} 帧", *notes)
    return affected, len(frames)


if __name__ == "__main__":
    paths = [Path(arg) for arg in sys.argv[1:]] or sorted(
        (root / "research_timeline" / "2026-12-17_COM4实机调试").glob("COM4_*.csv"))
    if not paths:
        raise SystemExit("未找到记录")
    counts = [review(path) for path in paths]
    print(f"共 {len(paths)} 份记录，{sum(a for a, _ in counts)}/{sum(n for _, n in counts)} 帧越界")
