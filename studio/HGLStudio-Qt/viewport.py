from finish import rounded
from economic import DIMENSIONS,INIT
import ctypes as ct
from pathlib import Path
from functools import lru_cache
import numpy as np
from math import sin,cos,radians
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QColor,QPen,QPainter,QImage,QLinearGradient,QRadialGradient,QFont
ROOT=Path(__file__).parent
native=ct.CDLL(str(ROOT/'raster.dll')).paint
native.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int,ct.c_int,ct.c_int]
native.restype=None
def transform(axis,angle,offset):
 m=np.eye(4);c=cos(radians(angle));s=sin(radians(angle))
 i=(axis+1)%3;k=(axis+2)%3;m[i,i]=m[k,k]=c;m[i,k]=-s;m[k,i]=s;m[:3,3]=offset
 return m
# Local STEP rotation axes for this assembly, independent of motor polarity.
# Reverse travel about the startup pose, never the absolute controller readings.
MOUNT_AXIS=(1,-1,-1,1,-1,-1)
MOUNT_REVERSED=' / '.join(f'J{i}' for i,sign in enumerate(MOUNT_AXIS,1) if sign<0)
def chain(q,*,mounted=False):
 h,d,l,f,e,w=DIMENSIONS
 m=[np.eye(4)]
 offsets=[(0,0,0),(d,0,h),(0,0,l),(0,0,e),(f,0,0),(0,0,0)]
 for i,(axis,pos) in enumerate(zip([2,1,1,0,1,0],offsets)):
  a=q[i]
  if mounted:
   a=INIT[i]+MOUNT_AXIS[i]*(a-INIT[i])
  if i==2:a-=90  # STEP elbow alignment, including in the mounted view
  m.append(m[-1]@transform(axis,a,pos))
 return np.array(m)
def tool_frame(frames):return frames[6]@transform(1,90,(DIMENSIONS[-1],0,0))
def tip(q):return tool_frame(chain(q))
@lru_cache(maxsize=1)
def mesh():
  """One immutable mesh, individual cameras and render layers per viewport."""
  with np.load(ROOT/'robot.npz') as a:vertices=a['v'];indices=a['i']
  for src,dst in [(0x03bcae,0xc7f348),(0x141f31,0x19161f),(0x263b52,0x322d40),(0x53667c,0x655977),(0xabb9cc,0xb9adc8),(0xe2e9f1,0xf7f4ff),(0xf9a230,0xc594ff)]:vertices[vertices[:,7]==src,7]=dst
  vertices.flags.writeable=False
  indices.flags.writeable=False
  return vertices,indices

class View(QWidget):
 def __init__(self):
  super().__init__();self.setMinimumSize(420,340)
  self.v,self.i=mesh()
  self.source='离线';self.q=[0,0,90,0,0,0];self.ref=None;self.shell=True;self.guides=False;self.labels=True;self.grid=True
  self.mounted=False
  self.drag=None;self._layers={};self.reset()
 def model_frames(self):
  return chain(self.q,mounted=self.mounted)
 def hideEvent(self,event):
  self._layers.clear()
  self.drag=None
  super().hideEvent(event)
 def reset(self,mode=0):
  self.az,self.el=[(.61,.35),(0,0),(1.5708,0),(0,1.57079)][mode];self.zoom=1;self.pan=QPointF();self.update()
 def mousePressEvent(self,e):self.drag=e.position()
 def mouseReleaseEvent(self,e):self.drag=None;self.update()
 def mouseMoveEvent(self,e):
  if self.drag is None:return
  d=e.position()-self.drag;self.drag=e.position()
  if e.buttons()&Qt.RightButton:self.pan+=d
  else:self.az-=d.x()*.009;self.el=np.clip(self.el+d.y()*.009,-1.56,1.57)
  self.update()
 def wheelEvent(self,e):
  self.zoom=np.clip(self.zoom*1.13**(e.angleDelta().y()/120),.28,5);self.update()
 def paintEvent(self,e):
  w=self.width();h=self.height();p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
  rounded(p,self,'stage',16)
  a,b=self.az,self.el;scale=min(w/585,h/466)*self.zoom
  cam=np.array([[cos(a),sin(a),0,0],[sin(a)*sin(b),-cos(a)*sin(b),-cos(b),0],[sin(a)*cos(b),-cos(a)*cos(b),sin(b),0]])*scale
  cam[:,3]=[w*.5+self.pan.x(),h*.5+self.pan.y(),0]-cam[:,:3]@[72,0,178]
  def pt(x):return QPointF(*x[:2])
  if self.grid:
   for i in range(-650,651,25):
    p.setPen(QPen(QColor('#9388aa' if i==0 else '#427e7296'),.9 if i%100==0 else .5))
    for line in [([i,-650,0,1],[i,650,0,1]),([-650,i,0,1],[650,i,0,1])]:p.drawLine(*[pt(cam@x) for x in line])
  p.save();p.translate(pt(cam@[0,0,0,1]));p.scale(scale,scale*(.15+abs(sin(b))))
  shadow=QRadialGradient(12,0,107);shadow.setColorAt(0,QColor(10,40,65,85));shadow.setColorAt(1,QColor(20,52,80,0));p.setBrush(shadow);p.setPen(Qt.NoPen);p.drawEllipse(QPointF(12,0),107,107);p.restore()
  def layer(frames,ghost):
   mats=cam@frames
   ss=1 if self.drag or self.moving or w*h>2000000 else 2
   # Drop an obsolete layer before allocating its replacement.
   key=(w,h,ss,self.shell,mats.tobytes())
   cached=self._layers.get(ghost)
   if cached is not None and cached[0]==key:
    p.drawImage(self.rect(),cached[1])
    return mats
   self._layers.pop(ghost,None)
   del cached
   mat=np.ascontiguousarray(mats*ss,dtype='f')
   image=QImage(w*ss,h*ss,QImage.Format_ARGB32);image.fill(0)
   native(ct.addressof(ct.c_char.from_buffer(image.bits())),w*ss,h*ss,mat.ctypes.data,self.v.ctypes.data,len(self.v),self.i.ctypes.data,self.i.size,self.shell,ghost)
   if ss>1:image=image.scaled(w,h,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
   self._layers[ghost]=(key,image)
   p.drawImage(self.rect(),image)
   return mats
  if self.ref is not None:layer(self.ref,1)
  else:self._layers.pop(1,None)
  frames=self.model_frames()
  tool=tool_frame(frames)
  m=layer(frames,0)
  def proj(i,x=0,y=0,z=0):return pt(m[i]@[x,y,z,1])
  end=proj(6,DIMENSIONS[-1])
  if self.guides:
   p.setPen(QPen(QColor('#f28b22'),2))
   path=[proj(0),proj(1,0,0,DIMENSIONS[0]),proj(2),proj(3),proj(4),proj(5),end]
   for x,y in zip(path,path[1:]):p.drawLine(x,y)
   p.setPen(QPen(QColor('#00b5b1'),2))
   for i in [2,3,5]:p.drawLine(proj(i,0,-54),proj(i,0,54))
   for x in path:p.drawEllipse(x,3,3)
  for col,axis in zip(['#d95a45','#32a66b','#347ad5'],np.eye(3)):
   p.setPen(QPen(QColor(col),1.6));p.drawLine(end,pt(cam@tool@[*list(axis*34),1]))
  p.setFont(QFont('Consolas',10,QFont.Bold))
  if self.labels:
   prev=[]
   for i,(anchor,offset) in enumerate(zip([proj(1,-24,0,102),proj(2),proj(3),proj(4,48),proj(5),proj(6,71)],[(-51,-8),(-62,-4),(-59,-16),(0,-54),(20,44),(40,-32)])):
    center=anchor+QPointF(*offset)
    while any(abs(center.x()-x.x())<43 and abs(center.y()-x.y())<26 for x in prev):center-=QPointF(0,28)
    prev.append(center);r=QRectF(center.x()-16,center.y()-11,32,22)
    p.setPen(QPen(QColor('#534866'),1));p.drawLine(anchor,center);p.setPen(Qt.NoPen);p.setBrush(QColor('#242129'));p.drawRoundedRect(r,6,6)
    p.setPen(Qt.white);p.drawText(r,Qt.AlignCenter,'J'+str(i+1))
  p.setPen(QColor('#554b69'));p.setFont(QFont('Microsoft YaHei UI',9));p.drawText(16,25,'STEP     ·     '+('装饰外壳' if self.shell else '原始外观'))
  if self.mounted:p.drawText(155,25,f'装配反向   {MOUNT_REVERSED}   ·   未标定')
  if self.source in ('主控缓存','历史帧','冻结','导入 CSV'):
   text=self.source+'   /   未核实 · 逐轴状态未知'
   r=QRectF(w-258,h-43,245,30)
   p.setPen(Qt.NoPen);p.setBrush(QColor('#302535'));p.drawRoundedRect(r,12,12)
   p.setPen(QColor('#f6eeff'));p.drawText(r,Qt.AlignCenter,text)
  if self.ref is not None:
   d=np.linalg.norm(tool[:3,3]-tool_frame(self.ref)[:3,3]);p.setPen(QColor('#a55700'));p.drawText(16,47,f'橙色参考   Δ XYZ  {d:.2f} mm')
  if self.frozen:p.fillRect(self.rect(),QColor(255,255,255,130));p.setPen(QColor('#a33c14'));p.drawText(self.rect(),Qt.AlignCenter,'画面已冻结   /   非实时')
  p.end()
 moving=False
 frozen=False
