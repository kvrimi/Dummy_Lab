"""Core-STM32F4-fw_inverse3_v3.bin. Constants are controller-side only."""
from math import isfinite

INIT = (0, -75, 180, 0, 0, 0)
RATIO = (50, 50, 50, 50, 50, 1)
INVERT = (False, True, False, True, True, False)
LIMITS = ((-170,170), (-75,90), (35,180), (-180,180), (-120,120), (-720,720))
DIMENSIONS = (134,35,146,117,52,62.5)
HOME = [0,0,90,0,0,0]  # demonstration, unrelated to the controller's startup cache
CACHE_NOTICE = '主控缓存 · 同源计算 · 逐轴状态未知'

def violations(q):
    if len(q) != 6:
        return ['需要六个关节角']
    return [f'J{i} {x:g}° [{lo}, {hi}]' for i,(x,(lo,hi)) in enumerate(zip(q,LIMITS),1)
            if not isfinite(x) or not lo <= x <= hi]

def require_pose(q, source=''):
    errors = violations(q)
    if errors:
        raise ValueError(source + '越界  ' + '  ·  '.join(errors))

def axis_state(i, x):
    a,b = LIMITS[i]
    if not a <= x <= b:
        return '越界'
    if min(x-a,b-x) <= .005:
        return '临界'
    return '同初值' if x == INIT[i] else '未知'

def limit_excess(i, x):
    """Distance outside the controller target range, using the unmodified reading."""
    lo, hi = LIMITS[i]
    if not isfinite(x):
        return '非有限值'
    if lo <= x <= hi:
        return ''
    amount = lo-x if x < lo else x-hi
    value = f'{amount:.2f}°' if amount >= .005 else '不足 0.005°'
    return ('低于下限 ' if x < lo else '高于上限 ') + value

def warning(q, pose, *, readback=False):
    if readback:
        excess = [f'J{i+1} {msg}' for i,x in enumerate(q) if (msg := limit_excess(i,x))]
        parts = ['原角越界（软件目标范围）  ' + '  ·  '.join(excess)] if excess else []
    else:
        parts = violations(q)
    if abs(pose[4]) >= 89.18:
        parts.append('近欧拉奇异，RX / RZ 耦合')
    if abs(q[4]) < .5:
        parts.append('腕部近奇异，J4 / J6 近共轴')
    return '  ·  '.join(parts)
