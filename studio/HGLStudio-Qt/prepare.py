"""Build native mesh buffers. No runtime JS or STEP parser."""
from pathlib import Path
import numpy as np,json,base64
import gzip
parts=json.loads(gzip.decompress((Path(__file__).parent/'assets/step-mesh.json.gz').read_bytes()))
palette=dict(white=0xe2e9f1,navy=0x263b52,black=0x141f31,teal=0x03bcae,silver=0xabb9cc,steel=0x53667c,amber=0xf9a230)
vertices=[];indices=[];size=0
def add(j,v,t,color,n=None,deco=True):
 global size
 v=np.asarray(v,float);t=np.asarray(t,'i').reshape(-1,3)
 if n is None:
  a,b,c=v[t].transpose(1,0,2);face=np.cross(b-a,c-a)
  n=np.array([np.bincount(t.ravel(),weights=x.repeat(3),minlength=len(v)) for x in face.T]).T
  n/=np.maximum(1e-10,np.linalg.norm(n,axis=1,keepdims=True))
 vertices.append(np.column_stack([v,n,np.tile([j,palette[color],int(deco)],(len(v),1))]))
 indices.append(t+size);size+=len(v)
def step(z,a,b):
 t=np.clip((z-a)/(b-a),0,1);return t*t*(3-2*t)
for j,i,color,coords,tris in parts:
 v=np.frombuffer(base64.b64decode(coords),'<i2').reshape(-1,3)/100
 if j<=1:v[:,2]+=15
 if i==18:v[:,2]-=.5*step(v[:,2],47,100)
 if 47<=i<=62:v[:,2]-=.5
 if i in (87,132):v[:,0]+=.5*step(v[:,0],40,87)
 if 88<=i<=119:v[:,0]+=.5
 add(j,v,np.frombuffer(base64.b64decode(tris),'<u2'),color,deco=False)
def box(j,center,dims,r,color='white',deco=True):
 half=np.array(dims)/2;inner=half-r
 for ax in range(3):
  for sign in (-1,1):
   def steps(a):
    hi=half[a];return np.unique(np.r_[np.linspace(-hi,-hi+r,6),np.linspace(hi-r,hi,6)])
   u,v=np.meshgrid(steps((ax+1)%3),steps((ax+2)%3))
   p=np.roll(np.stack([u*0+half[ax]*sign,u,v],2),ax,axis=2).reshape(-1,3)
   q=np.clip(p,-inner,inner);n=p-q;n/=np.linalg.norm(n,axis=1,keepdims=True)
   grid=np.arange(len(p)).reshape(u.shape)
   a=grid[:-1,:-1].flatten();w=u.shape[1]
   t=np.column_stack([a,a+1,a+w,a+1,a+1+w,a+w])
   add(j,q+r*n+center,t,color,n,deco)
def disk(j,x,y,z,r,h,color,axis=1):
 a=np.arange(65)*np.pi/32;b=np.column_stack([np.cos(a),a*0,np.sin(a)])
 for side in (-1,1):
  q=b*r;q[:,1]=side*h/2
  pts=np.vstack([q,[0,side*h/2,0]])
  norm=np.tile([0,side,0],(66,1))
  add(j,np.roll(pts,axis-1,1)+[x,y,z],[[65,i,i+1] for i in range(64)],color,np.roll(norm,axis-1,1))
 q=np.tile(b*r,(2,1));q[:65,1]=-h/2;q[65:,1]=h/2
 add(j,np.roll(q,axis-1,1)+[x,y,z],[[i,i+1,i+65,i+1,i+66,i+65] for i in range(64)],color,np.roll(np.tile(b,(2,1)),axis-1,1))
box(0,[0,0,7.5],[97,97,15],4,'navy',False)
box(6,[72,2.05,0],[7,.4,2.5],.13,'black',False)
# rounded service covers with recessed dark inserts, captive fasteners and axis markers
box(2,[-2,-16,73],[54,51,111],10)
box(2,[-2,-41,73],[34,3,81],1.4,'navy')
for z in range(49,74,5):box(2,[-2,-42.8,z],[21,1.3,2],.55,'steel')
box(2,[-2,-43,100],[19,1.5,3],.7,'teal')
for x in [-20,16]:
 for z in [31,115]:disk(2,x,-41.4,z,1.65,1,'steel')
for j,z,r in [(2,0,17),(3,0,17),(5,0,14)]:
 x=35 if j==1 else 0;y=-31 if j!=5 else -19
 for offset,rr,c in [(0,r,'navy'),(-1.8,r*.83,'silver'),(-3,r*.7,'black'),(-4,r*.46,'teal')]:
  disk(j,x,y+offset,z,rr,2.2,c)
 box(j,[x,y-5.3,z+4],[1.8,1,5],.4)
box(3,[-43,0,52],[43,41,42],8)
box(3,[-60,0,52],[12,42,43],5,'navy')
box(3,[-55,0,52],[2.6,42.4,43.4],1.2,'teal')
for z in [46,50,54,58]:box(3,[-66,0,z],[1,23,1.8],.4,'steel')
box(4,[65,1,0],[66,54,44],10)
box(4,[78,-29,0],[94,5,35],2.45,'white')
box(4,[76,-32,0],[63,2,13],.97,'navy')
box(4,[55,-33,0],[14,1,3],.45,'teal')
for x in [90,94,98]:box(4,[x,-33,0],[2,1,6],.45,'steel')
box(5,[41,-1,0],[39,42,40],7)
box(5,[49,-1,0],[5,43,41],2.4,'navy')
box(5,[52,-1,0],[2,43,41],.95,'teal')
disk(5,63,0,0,13,2.5,'navy',0)
disk(5,64,0,0,8,2,'silver',0)
disk(5,65,0,0,4,1,'black',0)
disk(0,49,0,50,19,4,'steel',0)
disk(0,51,0,50,16,3,'black',0)
disk(0,53,0,50,9,2,'teal',0)
disk(0,54,0,50,7,2,'navy',0)
box(0,[0,-49.5,50],[55,3,46],1.4,'navy')
for z in range(40,65,5):box(0,[0,-51,z],[34,1.2,2],.5,'black')
disk(1,0,0,104,35,4,'teal',2)
np.savez_compressed('robot.npz',v=np.vstack(vertices).astype('f'),i=np.vstack(indices).astype('i'))
print(size, len(parts))

