"""Offline forward kinematics, no device I/O. Input: controller joint angles in degrees."""
from math import radians,degrees,sin,cos,atan2,hypot,dist
from struct import unpack_from,pack
from pathlib import Path
def fk(q,dimensions):
    h,d,l,f,e,w=dimensions
    R=[[1,0,0],[0,1,0],[0,0,1]]
    p=[0,0,0]
    for angle,off,twist,t in zip(q,[0,-90,90,0,0,0],[-90,0,90,-90,90,0],[(d,-h,0),(l,0,0),(-e,0,f),(0,0,0),(0,0,0),(0,0,w)],strict=True):
        a,b=radians(angle+off),radians(twist)
        M=[[cos(a),-sin(a)*cos(b),sin(a)*sin(b)],[sin(a),cos(a)*cos(b),-cos(a)*sin(b)],[0,sin(b),cos(b)]]
        R=[[sum(x*y for x,y in zip(row,col)) for col in zip(*M)] for row in R]
        p=[v+sum(x*y for x,y in zip(row,t)) for v,row in zip(p,R)]
    r=R
    if abs(r[2][0])>=.9999:
        abc=[atan2(r[0][1],r[1][1]) if r[2][0]<0 else -atan2(r[0][1],r[1][1]),radians(90 if r[2][0]<0 else -90),0]
    else:
        abc=[atan2(r[2][1],r[2][2]),atan2(-r[2][0],hypot(r[0][0],r[1][0])),atan2(r[1][0],r[0][0])]
    return p+list(map(degrees,abc))
q=[.30,-78.31,180.12,1.46,-1.55,1.56]
observed=[78.69,.36,179.39,163.83,79.31,163.81]
v2=[109,35,146,115,52,72]
candidate=[134,35,146,117,52,62.5]
if __name__=='__main__':
    for model in (v2,candidate):
        pred=fk(q,model)
        print(model, [round(x,4) for x in pred], 'XYZ error mm',round(dist(pred[:3],observed[:3]),4))
    for f in (Path(__file__).resolve().parents[2]/'Dummy资料'/'木子').rglob('Core*.bin'):
        b=f.read_bytes()
        i=b.find(pack('<6f',*(x/1000 for x in candidate[::-1])))
        print(f.name,'float sequence offset',hex(i))
