from PySide6.QtWidgets import QTabWidget
from panels import Lab
from workspace_pages import Points,Diagnostics
import csv,sys,time,math,bisect,os
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QSignalBlocker,QPointF,QRectF
from PySide6.QtGui import QFontDatabase,QFont,QIcon,QPixmap,QPainter,QColor
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QSlider,QDoubleSpinBox,QHBoxLayout,QVBoxLayout,QCheckBox,QFrame,QFileDialog,QMessageBox,QSizePolicy)
from viewport import View,tip,chain,np,ROOT
from reference_fk import fk,candidate,observed,q as historic
from monitor import Monitor,parse
HOME=[0,0,90,0,0,0]
LIMITS=[(-170,170),(-75,90),(35,180),(-180,180),(-120,120),(-720,720)]
def diff(q,pose):
 x,y,z=np.radians(pose[3:]);c=np.cos;s=np.sin
 R=np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]])@np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])@np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]])
 M=tip(q)
 return np.linalg.norm(M[:3,3]-pose[:3]),np.degrees(np.arccos(np.clip((np.trace(M[:3,:3].T@R)-1)/2,-1,1)))
def validate():
 rng=np.random.default_rng(77);err=0
 for v in [HOME,historic,*rng.uniform(-170,170,(499,6)).tolist()]:
  pose=fk(v,candidate);M=tip(v)
  err=max(err,float(np.linalg.norm(M[:3,3]-pose[:3])))
  if abs(M[2,0])<.9999 and diff(v,pose)[1]>.0001:raise ValueError('末端方向异常')
 if err>1e-7 or diff(historic,observed)[0]>.03:raise ValueError('模型误差超限')
 return err
def row(*items):
 l=QHBoxLayout();l.setSpacing(8)
 for i in items:
  if i is None:l.addStretch()
  elif isinstance(i,int):l.addSpacing(i)
  else:l.addWidget(i)
 return l
def label(s,name=''):
 b=QLabel(s);b.setObjectName(name);return b
def button(s,f,name=''):
 b=QPushButton(s);b.setObjectName(name);b.clicked.connect(lambda checked=False:f());b.setCursor(Qt.PointingHandCursor);return b
def check(s,v,f):
 b=QCheckBox(s);b.setChecked(v);b.toggled.connect(f);return b
def card():
 w=QFrame();w.setObjectName('card');l=QVBoxLayout(w);l.setSpacing(10);l.setContentsMargins(15,12,15,12);return w,l
def load_csv(path):
 if Path(path).stat().st_size>8000000:raise ValueError()
 data=[]
 with open(path,encoding='utf-8-sig',newline='') as f:
  for i,r in enumerate(csv.reader(f)):
   if i==0 and r and r[0].lower().startswith('time'):continue
   if len(r)!=7 or len(data)>=50000:raise ValueError()
   try:t=float(r[0])
   except ValueError:t=datetime.fromisoformat(r[0]).timestamp()
   if not data:start=t
   t-=start;v=list(map(float,r[1:]))
   if not 0<=t<=86400 or (data and t<=data[-1][0]) or not all(abs(x)<=3600 for x in v):raise ValueError()
   data.append((t,v))
 if not data:raise ValueError()
 return data
class Studio(QWidget):
 def __init__(self):
  super().__init__();self.setWindowTitle('HGL Studio   /   六轴姿态工作台   ·   Qt 桌面版')
  self.setWindowIcon(QIcon(str(ROOT/'arm.ico')))
  self.resize(1360,850);self.setMinimumSize(1060,700)
  self.worker=None;self.frames=[];self.t=0;self.log=[];self.last=0
  self.playTimer=QTimer(self);self.playTimer.timeout.connect(self.tick)
  self.watch=QTimer(self);self.watch.timeout.connect(self.timeout);self.watch.start(250)
  self.view=View();self.view.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
  outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
  header=QFrame();header.setObjectName('header');header.setFixedHeight(62)
  self.status=label('●  离线仿真','status');self.connectBtn=button('连接实机  ·  只读',self.connect,'primary')
  logo=label('','logo');logo.setPixmap(QIcon(str(ROOT/'arm.ico')).pixmap(35,35))
  bar=row(12,logo,label('HGL Studio','brand'),9,label('2.1','subtitle'),None,self.status,18,label('COM4    115200','subtitle'),10,self.connectBtn,10)
  header.setLayout(bar);outer.addWidget(header)
  self.tabs=QTabWidget();outer.addWidget(self.tabs,1)
  stage=QWidget();self.tabs.addTab(stage,'三维姿态')
  body=QHBoxLayout(stage);body.setContentsMargins(14,10,14,12);body.setSpacing(14)
  left=QVBoxLayout();left.setSpacing(12);body.addLayout(left,7)
  right=QVBoxLayout();right.setSpacing(12);body.addLayout(right,3)
  w,l=card();left.addWidget(w,1)
  self.ref=button('设为参考',self.reference)
  l.addLayout(row(label('三维姿态','heading'),None,self.ref,*[button(n,lambda i=i:self.view.reset(i)) for i,n in enumerate(['复位视角','正视','侧视','俯视'])]))
  l.addWidget(self.view,1)
  self.shell=check('装饰外壳',True,lambda x:self.toggle('shell',x))
  l.addLayout(row(self.shell,check('固件轴线',False,lambda x:self.toggle('guides',x)),check('轴号',True,lambda x:self.toggle('labels',x)),check('网格',True,lambda x:self.toggle('grid',x)),None,label('左键旋转   右键平移   滚轮缩放','muted')))
  w,l=card();left.addWidget(w)
  self.selfBtn=button('模型自检',self.selftest);self.verify=button('历史帧校验',self.compare)
  l.addLayout(row(label('末端位姿','heading'),label('固件正解  /  不含夹爪','muted'),None,self.selfBtn,self.verify))
  nums=row();self.values=[]
  for i,n in enumerate(['X','Y','Z','RX','RY','RZ']):
   box=QFrame();box.setObjectName('val');bl=QVBoxLayout(box);bl.setContentsMargins(9,5,6,6);bl.setSpacing(3)
   bl.addWidget(label(n+('   mm' if i<3 else '   °'),'muted'));b=label('0.00','number');bl.addWidget(b);nums.addWidget(box,1);self.values.append(b)
  l.addLayout(nums)
  self.msg=label('离线仿真   /   滑块与轨迹仅改变模型，不发送运动指令。','result');self.msg.setWordWrap(True);l.addWidget(self.msg)
  w,l=card();right.addWidget(w,1);w.setMinimumWidth(355)
  self.jtitle=label('关节仿真','heading');reset=button('初始姿态',self.home)
  l.addLayout(row(self.jtitle,None,reset));self.disable=[reset,self.selfBtn];self.ctrl=[]
  for i,n in enumerate(['基座','肩部','肘部','前臂','手腕','末端']):
   s=QSlider(Qt.Horizontal);s.setMinimumWidth(80);s.setSingleStep(10);s.setPageStep(100);s.setRange(*(v*100 for v in LIMITS[i]))
   b=QDoubleSpinBox();b.setRange(-3600,3600);b.setDecimals(2);b.setButtonSymbols(QDoubleSpinBox.NoButtons);b.setAlignment(Qt.AlignRight);b.setKeyboardTracking(False);b.setFixedWidth(77)
   s.valueChanged.connect(lambda v,i=i:self.edit(i,v/100));b.valueChanged.connect(lambda v,i=i:self.edit(i,v))
   self.ctrl.append((s,b));self.disable.extend([s,b])
   l.addLayout(row(label('J'+str(i+1),'joint'),label(n,'muted'),s,b,label('°','muted')),1)
  self.hint=label('原始角度直映  ·  橙色表示超出参考范围','muted');l.addWidget(self.hint)
  w,l=card();right.addWidget(w);self.tt=label('轨迹仿真','heading')
  imp=button('导入 CSV',self.importCSV);self.save=button('导出',self.exportCSV)
  l.addLayout(row(self.tt,None,imp,self.save))
  self.play=button('播放',self.start,'primary');self.seek=QSlider(Qt.Horizontal);self.seek.setRange(0,10000);self.seek.valueChanged.connect(self.scrub);self.duration=label('0.0 s','muted')
  l.addLayout(row(self.play,self.seek,self.duration))
  add=button('记录关键帧',self.add);clear=button('清空',self.clear);demo=button('示例',self.demo)
  self.count=label('','muted');l.addLayout(row(add,clear,demo,None,self.count))
  self.disable.extend([imp,self.play,self.seek,add,clear,demo])
  note=label('候选固件参数  ·  未核实机械零位与轴向。\n主控回读无法独立证明实物姿态正确。','note');note.setWordWrap(True);right.addWidget(note)
  self.lab=Lab();self.points=Points(self);self.diag=Diagnostics(self)
  self.tabs.addTab(self.points,'点位编排')
  self.tabs.addTab(self.lab,'离线调参')
  self.tabs.addTab(self.diag,'曲线与诊断')
  self.disable.extend([self.points.runBtn,self.points.openBtn])
  self.tabs.currentChanged.connect(self.page)
  self.demo()
 def page(self,i):
  if i:self.pause()
  if i==1:self.points.view.shell=self.view.shell;self.points.view.guides=self.view.guides;self.points.view.update()
  if i==3:self.diag.refresh()
 def toggle(self,key,x):
  setattr(self.view,key,x);self.view.update()
 def edit(self,i,v):
  if self.worker:return
  self.pause();q=self.view.q.copy();q[i]=v;self.display(q)
 def home(self):self.pause();self.display(HOME)
 def display(self,v):
  if not self.worker and self.msg.text().startswith('历史帧') and v!=historic:self.msg.setText('离线仿真  ·  关节角已更新')
  self.view.frozen=False;self.view.q=list(v)
  for (s,b),x,(a,c) in zip(self.ctrl,v,LIMITS):
   with QSignalBlocker(s),QSignalBlocker(b):
    k=round(x*100);s.setRange(min(k,a*100),max(k,c*100));s.setValue(k);b.setValue(x)
   b.setStyleSheet('color:#b65100' if x<a or x>c else '')
  for b,x in zip(self.values,fk(v,candidate)):b.setText(f'{x if abs(x)>.005 else 0:.2f}')
  self.view.update()
 def reference(self):
  if self.view.ref is None and self.view.frozen:return
  self.view.ref=self.view.q.copy() if self.view.ref is None else None
  self.ref.setText('移除参考' if self.view.ref else '设为参考');self.view.update()
 def selftest(self):
  self.pause()
  try:self.msg.setText(f'501 组正解对照通过   ·   最大位置差 {validate():.2e} mm   /   仅验证模型')
  except ValueError as e:self.msg.setText(str(e))
 def compare(self):
  if self.worker:
   self.worker.check.set();self.verify.setEnabled(False);self.msg.setText('等待静态采样…')
  else:
   self.pause();self.display(historic);self.report(historic,observed,'历史帧')
 def report(self,q,p,tag):
  d,a=diff(q,p);self.msg.setText(f'{tag}   /   正解与主控相差 {d:.4f} mm  ·  {a:.3f}°'+('   请核对' if d>.5 or a>1 else ''))
 def progress(self):
  data=self.log if self.worker else self.frames;t=(data[-1][0] if data else 0) if self.worker else self.t
  with QSignalBlocker(self.seek):self.seek.setValue(round(10000*t/data[-1][0]) if data and data[-1][0] else 0)
  self.count.setText(f'{len(data)} 帧');self.duration.setText(f'{t:.1f} s')
 def pause(self):
  self.playTimer.stop();self.play.setText('播放');self.view.moving=False;self.view.update()
 def demo(self):
  self.pause();self.trackSource="离线示例 · 非实测";self.frames=[(2*i,v.copy()) for i,v in enumerate([HOME,[35,22,72,30,25,60],[-25,15,110,-35,-40,-65],HOME])];self.showtime(0)
 def add(self):
  self.pause();self.trackSource="离线编辑 · 关键帧";self.frames=list(self.frames);self.t=self.frames[-1][0]+2 if self.frames else 0;self.frames.append((self.t,self.view.q.copy()));self.progress()
 def clear(self):self.pause();self.trackSource="离线轨迹";self.frames=[];self.t=0;self.progress()
 def start(self):
  if self.playTimer.isActive():self.pause();return
  if len(self.frames)<2:self.msg.setText('播放至少需要两个关键帧');return
  if self.t>=self.frames[-1][0]:self.t=0
  self.startTime=time.monotonic()-self.t;self.play.setText('暂停');self.view.moving=True;self.playTimer.start(32)
 def tick(self):
  self.showtime(time.monotonic()-self.startTime)
  if self.t>=self.frames[-1][0]:self.pause()
 def scrub(self,value):
  self.pause()
  if self.frames:self.showtime(value*self.frames[-1][0]/10000)
 def showtime(self,t):
  self.t=min(t,self.frames[-1][0]);i=bisect.bisect_left(self.frames,self.t,key=lambda p:p[0])
  a,x=self.frames[max(0,i-1)];b,y=self.frames[i];u=(self.t-a)/(b-a or 1)
  self.display([v+(w-v)*u for v,w in zip(x,y)]);self.progress()
 def importCSV(self):
  self.pause();path=QFileDialog.getOpenFileName(self,'导入轨迹','','轨迹 (*.csv)')[0]
  if not path:return
  try:self.frames=load_csv(path);self.trackSource="导入 CSV · 离线数据";self.showtime(0);self.msg.setText('已导入轨迹，仅离线回放')
  except (ValueError,OSError,OverflowError,csv.Error):self.msg.setText('CSV 格式错误，需递增时间加六个角度')
 def exportCSV(self):
  data=list(self.log if self.worker else self.frames)
  if not data:self.msg.setText('没有可导出的数据');return
  path=QFileDialog.getSaveFileName(self,'保存轨迹','HGL.csv','轨迹 (*.csv)')[0]
  if path:
   try:
    with open(path,'w',newline='',encoding='utf-8') as f:
     w=csv.writer(f);w.writerow(['time_s']+['J%d_deg'%i for i in range(1,7)])
     for t,q in data:w.writerow([t,*q])
    self.msg.setText('已保存 '+str(len(data))+' 帧')
   except OSError:self.msg.setText('写入失败，请检查文件是否被占用')
 def connect(self):
  if self.worker:self.stop();return
  self.pause()
  if QMessageBox.question(self,'只读监视 COM4','仅查询关节与位姿，打开串口仍可能触发设备复位。\n请先固定机械臂、清空运动范围并确保能立即断电。\n断开监视不会停止电机。是否确认连接？',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
  self.begin(Monitor())
 def begin(self,worker):
  self.diag.lastcheck='本次连接尚未核对'
  self.worker=worker;self.last=0;self.log=[];self.progress()
  for b in self.disable:b.setEnabled(False)
  self.view.frozen=True;self.view.update();self.status.setText('●  正在连接');self.connectBtn.setText('断开监视')
  self.verify.setText('核对主控位姿');self.verify.setEnabled(False);self.tt.setText('只读采样');self.jtitle.setText('原始关节反馈')
  self.msg.setText('正在核对 COM4 身份…');self.hint.setText('无法判断各轴在线或使能状态')
  self.diag.refresh()
  worker.frame.connect(self.receive);worker.finished.connect(self.finish);worker.start()
 def receive(self,frame):
  if not self.worker or self.worker.stop.is_set():return
  stamp,q,test=frame
  if time.monotonic()-stamp>1.6:self.stop('数据过期');return
  if not self.last:
   self.epoch=stamp;self.status.setText('●  只读监视');self.verify.setEnabled(True);self.msg.setText('正在读取原始角度。核对位姿时请保持静止。')
  self.last=stamp;self.log.append((stamp-self.epoch,q))
  if len(self.log)>50000:self.log.pop(0)
  self.display(q);self.progress()
  if test:
   self.verify.setEnabled(True)
   if max(abs(a-b) for a,b in zip(q,test[0]))>.02:self.msg.setText('关节角已变化，本次跳过比较')
   else:self.report(q,test[1],time.strftime('%H:%M:%S'))
   self.diag.lastcheck=self.msg.text()
  if self.tabs.currentIndex()==3:self.diag.refresh()
 def timeout(self):
  if self.worker and self.tabs.currentIndex()==3 and self.last and time.monotonic()-self.last>.35:self.diag.refresh()
  if self.worker and self.last and time.monotonic()-self.last>1.6:self.stop('反馈超时')
 def stop(self,why='已停止监视'):
  self.worker.reason=why;self.worker.stop.set();self.connectBtn.setEnabled(False);self.view.frozen=True;self.view.update()
 def finish(self):
  w=self.worker;self.worker=None;self.status.setText('●  离线仿真');self.connectBtn.setText('连接实机  ·  只读')
  for b in [*self.disable,self.connectBtn,self.verify]:b.setEnabled(True)
  self.verify.setText('历史帧校验');self.tt.setText('轨迹仿真');self.jtitle.setText('关节仿真')
  self.hint.setText('原始角度直映  ·  橙色表示超出参考范围')
  if self.log:self.trackSource="已断开 · 记录回放";self.frames=self.log;self.t=self.frames[-1][0]
  self.diag.lastcheck=w.reason+'。'+('核对未完成' if '等待' in self.diag.lastcheck else self.diag.lastcheck)
  self.diag.refresh()
  self.view.frozen=bool(self.log);self.view.update();self.progress();self.msg.setText(w.reason+'  /  断开监视不会停止电机');w.deleteLater()
 def closeEvent(self,e):
  if self.worker:
   self.worker.stop.set()
   if not self.worker.wait(2500):e.ignore();return
  e.accept()
def app():
 a=QApplication(sys.argv)
 for f in ('msyh.ttc','msyhbd.ttc','consola.ttf','consolab.ttf'):
  QFontDatabase.addApplicationFont(os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts',f))
 a.setFont(QFont('Microsoft YaHei UI',10))
 a.setStyleSheet((ROOT/'style.qss').read_text(encoding='utf8'))
 return a
if __name__=='__main__':
 a=app();window=Studio()
 if '--preview' in sys.argv:
  window.grab().save('preview.png');window.shell.click();window.grab().save('bare.png');window.shell.click();window.reference();window.compare();window.grab().save('comparison.png')
  window.reference();window.demo()
  for i,(_,q) in enumerate(window.frames):
   window.points.table.setCurrentCell(i,0);window.points.set_angles(q);window.points.store()
  for i,name in enumerate(['points','lab','diagnostics'],1):
   window.tabs.setCurrentIndex(i);a.processEvents();window.grab().save(name+'.png')
 else:
  screen=a.primaryScreen().availableGeometry();window.resize(min(1360,screen.width()-25),min(850,screen.height()-55));window.show();sys.exit(a.exec())
