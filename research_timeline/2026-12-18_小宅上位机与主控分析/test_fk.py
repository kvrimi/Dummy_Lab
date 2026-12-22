import subprocess,random,math
from fk_check import q,observed,v2,candidate,fk
random.seed(1701)
for angles in [q,[0]*6,[0,0,90,0,0,0]]+[[random.uniform(-170,170) for i in range(6)] for j in range(100)]:
 a=fk(angles,candidate)
 b=list(map(float,subprocess.check_output(['./fk_offline.exe',*map(str,angles)]).split()))
 assert len(b)==6 and math.dist(a[:3],b[:3])<1e-5 and max(abs((x-y+180)%360-180) for x,y in zip(a[3:],b[3:]))<1e-5
print('PASS 103 offline comparisons: standard DH vs source-style vector composition')
print('Recorded',observed)
for v in [candidate,v2]:
 p=fk(q,v)
 print(v,p,math.dist(observed[:3],p[:3]))
