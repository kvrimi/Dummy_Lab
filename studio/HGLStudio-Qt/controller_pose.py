"""Local reproduction of inverse3_v3 SolveFK. Keep the ideal model independent."""
from math import atan2, pi, sin, sqrt
import numpy as np
from economic import DIMENSIONS

F = np.float32
DEG = F(57.295777754771045)
HALF_PI = F(pi / 2)
# CMSIS fast sin/cos interpolate a 512-interval sine table. Exact quadrant
# zeros matter for the signs of atan2 at 180 degrees.
_TABLE = [F(sin(i * pi / 256)) for i in range(513)]
_TABLE[256] = _TABLE[512] = F(0)
_OFFSETS = (0, -HALF_PI, HALF_PI, 0, 0, 0)
_TWISTS = ((0,-1), (1,0), (0,1), (0,-1), (0,1), (1,0))
_H, _D, _L, _F, _E, _W = (F(n/1000) for n in DIMENSIONS)
_LINKS = ((_D,-_H,0), (_L,0,0), (-_E,0,_F), None, None, (0,0,_W))


def _sine(turns):
    scaled = F((turns - F(np.floor(turns))) * F(512))
    index = int(scaled)
    fraction = scaled - F(index)
    index %= 512
    return (F(1) - fraction) * _TABLE[index] + fraction * _TABLE[index+1]


def controller_fk(joints):
    """Estimate the six displayed values from joint degrees, without hardware."""
    if len(joints) != 6:
        raise ValueError('需要六轴关节角')
    rot = np.eye(3, dtype=F)
    point = np.zeros(3, dtype=F)
    for q, offset, (ca, sa), link in zip(joints, _OFFSETS, _TWISTS, _LINKS):
        radians = F(q) / DEG + F(offset)
        turns = radians * F(0.159154943092)
        s, c = _sine(turns), _sine(turns + F(.25))
        m = np.array(((c,-ca*s,sa*s), (s,ca*c,-sa*c), (0,sa,ca)), dtype=F)
        # Keep the three additions in the same order as MatMultiply.
        rot = sum(rot[:, k:k+1] * m[k] for k in range(3))
        if link:
            point += sum(rot[:, k] * F(v) for k, v in enumerate(link))
    r = rot
    if abs(float(r[2,0])) >= .9999:
        sign = 1 if r[2,0] < 0 else -1
        angles = (sign * atan2(r[0,1], r[1,1]), sign * HALF_PI, 0)
    else:
        angles = (atan2(r[2,1], r[2,2]),
                  atan2(-r[2,0], F(sqrt(r[0,0]*r[0,0] + r[1,0]*r[1,0]))),
                  atan2(r[1,0], r[0,0]))
    return (point * F(1000)).tolist() + (np.array(angles, dtype=F) * DEG).tolist()
