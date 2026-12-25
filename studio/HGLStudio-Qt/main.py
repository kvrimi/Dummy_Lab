import os
# Only small 3x3/4x4 matrix operations. Avoid allocating a pool per CPU core.
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

from PySide6.QtWidgets import QStackedWidget,QTabBar
from finish import Panel,transport_icon
from brand import signature
from panels import Lab
from workspace_pages import Points,Diagnostics
from telemetry import Frames,raw_rows
import csv,sys,time,bisect
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QSignalBlocker
from PySide6.QtGui import QFontDatabase,QFont,QIcon
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QSlider,QDoubleSpinBox,QComboBox,QHBoxLayout,QVBoxLayout,QCheckBox,QFrame,QFileDialog,QMessageBox,QSizePolicy)
from viewport import View,tip,np,ROOT,AXIS_SIGN
from reference_fk import fk,candidate,observed,q as historic
from monitor import Monitor,FRAME_AGE
from economic import HOME,LIMITS,INIT,axis_state,warning,require_pose,CACHE_NOTICE,limit_excess
from controller_pose import controller_fk
from pose_check import PoseCheck,diff
from control_sim import (MODE_READONLY,MODE_CONTROL,ControlSimulator,plan_move_j,
                         format_command,SIM_DEFAULT_SPEED_PCT)
from bench_tx import BenchSession,BENCH_MAX_SPEED_PCT
def validate():
 rng=np.random.default_rng(77);err=0
 lo,hi=zip(*LIMITS)
 for v in [HOME,historic,*rng.uniform(lo,hi,(499,6)).tolist()]:
  pose=fk(v,candidate);M=tip(v)
  err=max(err,float(np.linalg.norm(M[:3,3]-pose[:3])))
  tol=.82 if abs(M[2,0])>=.9999 else .0001
  if diff(v,pose)[1]>tol:raise ValueError('末端方向异常')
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
def card(kind=None):
 w=Panel(kind) if kind else QFrame();w.setObjectName('glass' if kind else 'card');l=QVBoxLayout(w);l.setSpacing(10);l.setContentsMargins(15,12,15,12);return w,l
def load_csv(path,diagnostic=False):
 if Path(path).stat().st_size>8000000:raise ValueError()
 data=Frames();order=list(range(6));clock=None;previous=None;cache=False
 with open(path,encoding='utf-8-sig',newline='') as f:
  for i,r in enumerate(csv.reader(f)):
   if i==0 and r and r[0].strip().lower().startswith('time'):
    if r[-1]=='cache_status':
     cache=True;r=r[:-1]
    names=[v.strip().lower().removesuffix('_deg') for v in r[1:]]
    axes=[f'j{n}' for n in range(1,7)]
    if r[0].strip().lower() not in ('time','time_s','timestamp') or sorted(names)!=axes:
     raise ValueError('表头需为 time、time_s 或 timestamp，及不重复的 J1 至 J6 角度列')
    order=[names.index(axis) for axis in axes]
    continue
   if cache:
    if len(r)!=8 or r[-1]!=CACHE_NOTICE:raise ValueError('缓存标识无效')
    r=r[:-1]
   if len(r)!=7 or len(data)>=50000:raise ValueError()
   try:t=float(r[0]);kind='seconds'
   except ValueError:
    dt=datetime.fromisoformat(r[0]);kind='local' if dt.tzinfo is None else 'absolute'
    t=dt.timestamp()
   if not data:start=t;clock=kind
   if kind!=clock:raise ValueError('时间列混用了不同的时间格式')
   t-=start;v=[float(r[1+k]) for k in order]
   if not 0<=t<=86400 or (previous is not None and t<=previous) or not all(abs(x)<=3600 for x in v):raise ValueError()
   if previous is not None and not np.isfinite(7200.0/(t-previous)):raise ValueError("时间间隔过小")
   if not diagnostic:require_pose(v,f'第 {i+1} 行')
   data.append((t,v));previous=t
 if not data:raise ValueError()
 return data
class Studio(QWidget):
 def __init__(self):
  super().__init__();self.setWindowTitle('rimi   /   六轴姿态工作台   ·   2.6')
  self.setWindowIcon(QIcon(str(ROOT/'arm.ico')))
  self.resize(1360,850);self.setMinimumSize(1060,700)
  self.mode=MODE_READONLY;self.sim=ControlSimulator(HOME);self.simAnim=None;self.bench=None
  self.offlinePose=(HOME.copy(),'离线')
  self.simTimer=QTimer(self);self.simTimer.timeout.connect(self.sim_tick)
  self._benchTarget=None;self._benchStable=0;self._benchLastTx=0.0
  self.benchSyncTimer=QTimer(self);self.benchSyncTimer.setInterval(150);self.benchSyncTimer.timeout.connect(self.bench_sync_readback)
  self.jogStep=2.0;self._jogActive=None
  self.jogTimer=QTimer(self);self.jogTimer.setInterval(110);self.jogTimer.timeout.connect(self._jog_repeat)
  self.check_pending=False;self.sessions=[];self.source="离线";self.worker=None;self.frames=[];self.t=0;self.log=Frames();self.last=0
  self.playTimer=QTimer(self);self.playTimer.timeout.connect(self.tick)
  self.watch=QTimer(self);self.watch.timeout.connect(self.timeout)
  self.view=View();self.view.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
  outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
  header=QFrame();header.setObjectName('header');header.setFixedHeight(66)
  self.status=label('●  未连接','status');self.connectBtn=button('只读连接',self.connect,'primary')
  self.modeReadBtn=QPushButton('只读模式');self.modeReadBtn.setObjectName('modeBtn');self.modeReadBtn.setCheckable(True);self.modeReadBtn.setChecked(True);self.modeReadBtn.setCursor(Qt.PointingHandCursor)
  self.modeCtrlBtn=QPushButton('操控模式');self.modeCtrlBtn.setObjectName('modeBtn');self.modeCtrlBtn.setCheckable(True);self.modeCtrlBtn.setCursor(Qt.PointingHandCursor)
  self.modeReadBtn.clicked.connect(lambda:self.set_mode(MODE_READONLY))
  self.modeCtrlBtn.clicked.connect(lambda:self.set_mode(MODE_CONTROL))
  logo=label('','logo');logo.setPixmap(signature());logo.setAccessibleName('rimi');logo.setToolTip('rimi  2.6')
  nav=self.nav=QTabBar();nav.setExpanding(False);nav.setDrawBase(False);nav.setCursor(Qt.PointingHandCursor)
  for item in ['三维姿态','点位编排','离线调参','曲线与诊断']:nav.addTab(item)
  bar=row(8,logo,6,self.modeReadBtn,self.modeCtrlBtn,None,nav,None,self.status,4,label('COM4 / 115200','subtitle'),5,self.connectBtn,8)
  header.setLayout(bar);outer.addWidget(header)
  self.tabs=QStackedWidget();outer.addWidget(self.tabs,1)
  self.tabs.currentChanged.connect(nav.setCurrentIndex);nav.currentChanged.connect(self.tabs.setCurrentIndex)
  stage=QWidget();self.tabs.addWidget(stage)
  body=QHBoxLayout(stage);body.setContentsMargins(16,0,16,16);body.setSpacing(14)
  left=QVBoxLayout();left.setSpacing(12);body.addLayout(left,7)
  right=QVBoxLayout();right.setSpacing(8);body.addLayout(right,3)
  w,l=card('stage');left.addWidget(w,1)
  self.ref=button('设为参考',self.reference)
  l.addLayout(row(label('姿态视图','heading'),None,self.ref,*[button(n,lambda i=i:self.view.reset(i)) for i,n in enumerate(['复位视角','正视','侧视','俯视'])]))
  l.addWidget(self.view,1)
  self.shell=check('装饰外壳',True,lambda x:self.toggle('shell',x))
  l.addLayout(row(self.shell,check('固件轴线',False,lambda x:self.toggle('guides',x)),check('轴号',True,lambda x:self.toggle('labels',x)),check('网格',True,lambda x:self.toggle('grid',x)),None,label('左键旋转   右键平移   滚轮缩放','muted')))
  w,l=card();left.addWidget(w)
  self.selfBtn=button('模型自检',self.selftest);self.verify=button('历史帧校验',self.compare)
  self.detailBtn=button('核对详情',self.details);self.detailBtn.setEnabled(False)
  self.poseNote=label('本地估算 · 不含夹爪','muted')
  l.addLayout(row(label('末端位姿','heading'),self.poseNote,None,self.selfBtn,self.verify,self.detailBtn))
  nums=row();self.values=[]
  for i,n in enumerate(['X','Y','Z','RX','RY','RZ']):
   box=QFrame();box.setObjectName('val');bl=QVBoxLayout(box);bl.setContentsMargins(9,5,6,6);bl.setSpacing(3)
   bl.addWidget(label(n+('   mm' if i<3 else '   °'),'muted'));b=label('0.00','number');bl.addWidget(b);nums.addWidget(box,1);self.values.append(b)
  l.addLayout(nums)
  self.msg=label('','result');self.msg.setWordWrap(True);l.addWidget(self.msg)
  w,l=card('deck');right.addWidget(w,1);w.setMinimumWidth(400);l.setSpacing(4);l.setContentsMargins(15,9,15,9)
  self.jtitle=label('关节仿真','deck');reset=button('L 形示例',self.home,'posePreset');self.homeBtn=reset
  self.rest=button('收纳参考',self.resting,'posePreset')
  self.rest.setToolTip('启动缓存 [0, -75, 180, 0, 0, 0]  ·  仅离线展示')
  reset.setToolTip('L 形 [0, 0, 90, 0, 0, 0]  ·  仅离线展示')
  l.addLayout(row(self.jtitle,None,reset,self.rest))
  # Compact Safety Deck (visible only in MODE_CONTROL)
  self.safetyDeck=QFrame();self.safetyDeck.setObjectName('safetyDeck')
  sl=QVBoxLayout(self.safetyDeck);sl.setContentsMargins(8,5,8,5);sl.setSpacing(4)
  self.enableBtn=button('使能(模拟)',self.sim_enable,'enableBtn')
  self.disableBtn=button('失能',self.sim_disable,'disableBtn')
  self.estopBtn=button('急停',self.sim_estop,'estopBtn')
  self.resetEstopBtn=button('解急停',self.sim_reset_estop,'resetEstopBtn')
  self.hwBtn=button('实机已锁',self.toggle_bench_hw,'hwLockBtn')
  self.hwBtn.setToolTip('点击解锁阶段 1 台架受控实机操控（COM4，限速 ≤20%，急停直发 !DISABLE，仅开放单步 MoveJ）。')
  self.lockBadge=self.hwBtn
  sl.addLayout(row(self.hwBtn,None,self.enableBtn,self.disableBtn,self.estopBtn,self.resetEstopBtn))
  self.speedSlider=QSlider(Qt.Horizontal);self.speedSlider.setRange(1,100);self.speedSlider.setValue(int(SIM_DEFAULT_SPEED_PCT));self.speedSlider.setFixedWidth(95)
  self.speedVal=label(f'{int(SIM_DEFAULT_SPEED_PCT)}%','muted')
  self.speedSlider.valueChanged.connect(self.sim_speed_changed)
  self.subJBtn=QPushButton('MoveJ');self.subJBtn.setObjectName('subModeBtn');self.subJBtn.setCheckable(True);self.subJBtn.setChecked(True)
  self.subLBtn=QPushButton('MoveL');self.subLBtn.setObjectName('subModeBtn');self.subLBtn.setCheckable(True)
  self.subJBtn.clicked.connect(lambda:self.set_ctrl_submode(0))
  self.subLBtn.clicked.connect(lambda:self.set_ctrl_submode(1))
  sl.addLayout(row(label('速度','muted'),self.speedSlider,self.speedVal,None,self.subJBtn,self.subLBtn))
  self.cmdPreview=label('[离线模拟] 待机（未下发任何实机指令）','cmdPreview');self.cmdPreview.setWordWrap(True)
  sl.addWidget(self.cmdPreview)
  self.safetyDeck.setVisible(False)
  l.addWidget(self.safetyDeck)
  # Sub-pages inside the right deck: 0 = Joint sliders (always self.ctrl), 1 = Cartesian MoveL
  self.deckStack=QStackedWidget();self.deckStack.setObjectName('motionControls');l.addWidget(self.deckStack,1)
  jPage=QWidget();jl=QVBoxLayout(jPage);jl.setContentsMargins(10,5,10,5);jl.setSpacing(2)
  self.ctrl=[];self.states=[];self.jogBtns=[]
  for i,n in enumerate(['基座','肩部','肘部','前臂','手腕','末端']):
   s=QSlider(Qt.Horizontal);s.setMinimumWidth(56);s.setSingleStep(10);s.setPageStep(100);s.setRange(*(v*100 for v in LIMITS[i]))
   b=QDoubleSpinBox();b.setRange(*LIMITS[i]);b.setDecimals(2);b.setButtonSymbols(QDoubleSpinBox.NoButtons);b.setAlignment(Qt.AlignRight);b.setKeyboardTracking(False);b.setFixedWidth(78)
   s.valueChanged.connect(lambda v,i=i:self.edit(i,v/100));b.valueChanged.connect(lambda v,i=i:self.edit(i,v))
   jm=QPushButton('−');jp=QPushButton('+')
   for jb,sgn in ((jm,-1),(jp,1)):
    jb.setFixedWidth(25);jb.setCursor(Qt.PointingHandCursor);jb.setFocusPolicy(Qt.NoFocus)
    jb.setToolTip('点按步进，长按连续低速移动')
    jb.pressed.connect(lambda k=i,d=sgn:self.jog_press(k,d))
    jb.released.connect(self.jog_release)
   self.jogBtns.append((jm,jp))
   self.ctrl.append((s,b))
   state=label(n,'axis');self.states.append((state,n))
   jl.addLayout(row(label('J'+str(i+1),'joint'),state,s,jm,b,jp,label('°','muted')),1)
  self.jogStepBox=QComboBox();self.jogStepBox.addItems(['1°','2°','5°']);self.jogStepBox.setCurrentIndex(1);self.jogStepBox.setFixedWidth(64)
  self.jogStepBox.currentTextChanged.connect(self._set_jog_step)
  self.jogStepLbl=label('点动步长','muted')
  self.execJBtn=button('执行 MoveJ（模拟）',self.sim_exec_j,'primary');self.execJBtn.setVisible(False)
  jl.addLayout(row(self.jogStepLbl,self.jogStepBox,self.execJBtn))
  self.deckStack.addWidget(jPage)
  cPage=QWidget();cl=QVBoxLayout(cPage);cl.setContentsMargins(10,5,10,5);cl.setSpacing(2)
  self.cartSpins=[]
  cartDefs=[('X',-500,500,'mm'),('Y',-500,500,'mm'),('Z',-100,600,'mm'),('RX',-180,180,'°'),('RY',-90,90,'°'),('RZ',-180,180,'°')]
  for idx,(name,lo,hi,unit) in enumerate(cartDefs):
   sp=QDoubleSpinBox();sp.setRange(lo,hi);sp.setDecimals(2);sp.setButtonSymbols(QDoubleSpinBox.NoButtons);sp.setAlignment(Qt.AlignRight);sp.setKeyboardTracking(False);sp.setFixedWidth(94)
   dec=button('−',lambda k=idx:self.cart_jog(k,-1))
   inc=button('+',lambda k=idx:self.cart_jog(k,1))
   dec.setFixedWidth(28);inc.setFixedWidth(28)
   self.cartSpins.append(sp)
   cl.addStretch(1)
   cl.addLayout(row(label(name,'joint'),label(unit,'muted'),None,dec,sp,inc))
  cl.addStretch(1)
  self.syncCartBtn=button('同步当前位姿',self.sync_cart_from_view)
  self.execLBtn=button('逆解并执行 MoveL（模拟）',self.sim_exec_l,'primary')
  cl.addLayout(row(self.syncCartBtn,None,label('步长 5mm / 5°','muted')))
  cl.addWidget(self.execLBtn)
  self.deckStack.addWidget(cPage)
  self.hint=label('','hint');self.hint.setWordWrap(True);l.addWidget(self.hint)
  w,l=card('glass');self.trackCard=w;right.addWidget(w);l.setSpacing(5);l.setContentsMargins(15,8,15,8);self.tt=label('轨迹仿真','heading')
  imp=button('导入 CSV',self.importCSV);self.save=button('导出',self.exportCSV)
  l.addLayout(row(self.tt,None,imp,self.save))
  self.play=button('播放',self.start,'primary');self.seek=QSlider(Qt.Horizontal);self.seek.setRange(0,10000);self.seek.valueChanged.connect(self.scrub);self.duration=label('0.0 s','muted')
  self.sampleTime=label('采样时长','muted');self.sampleTime.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
  l.addLayout(row(self.play,self.seek,self.sampleTime,self.duration))
  add=button('记录关键帧',self.add);clear=button('清空',self.clear);demo=button('示例',self.demo)
  self.sampleCount=label('关节帧数','muted')
  self.count=label('','muted');l.addLayout(row(add,clear,demo,self.sampleCount,None,self.count))
  self.addBtn=add
  self.offlineControls=(reset,self.rest,self.safetyDeck,self.execJBtn,self.jogStepLbl,self.jogStepBox,imp,self.play,self.seek,add,clear,demo)
  note=label('经济款  inverse3_v3   /   版本未回读\n各轴在线、使能未知。断开监视不会停机。','note');note.setWordWrap(True);right.addWidget(note)
  self.lab=Lab();self.points=Points(self);self.diag=Diagnostics(self)
  self.tabs.addWidget(self.points)
  self.tabs.addWidget(self.lab)
  self.tabs.addWidget(self.diag)
  self.tabs.currentChanged.connect(self.page)
  self._load_demo()
  self._apply_mode()
  self.display(HOME,'示意姿态')
 def can_control(self):
  return self.mode==MODE_CONTROL and self.worker is None
 def _apply_mode(self):
  control=self.can_control()
  if not control and self.tabs.currentWidget() in (self.points,self.lab):
   self.tabs.setCurrentIndex(0)
  for page in (self.points,self.lab):
   idx=self.tabs.indexOf(page)
   self.nav.setTabEnabled(idx,control)
   self.nav.setTabToolTip(idx,'' if control else '请切换至操控模式进行离线编辑')
   page.setEnabled(control)
  for widget in self.offlineControls:
   widget.setVisible(control);widget.setEnabled(control)
  for jm,jp in self.jogBtns:
   jm.setVisible(control);jp.setVisible(control)
   jm.setEnabled(control);jp.setEnabled(control)
  self.deckStack.setEnabled(control)
  for s,spin in self.ctrl:
   s.setVisible(True);spin.setReadOnly(not control)
  self.trackCard.setVisible(True)
  self.sampleTime.setVisible(not control);self.sampleCount.setVisible(not control)
  self.modeCtrlBtn.setEnabled(self.worker is None)
  self.connectBtn.setEnabled(not control)
  self.selfBtn.setEnabled(self.worker is None)
  self.tt.setText('轨迹仿真' if control else '只读采样')
  self.save.setText('导出' if control else '导出采样')
  self._refresh_mode_buttons()
  self._refresh_sim_ui()
  self.progress()
  self.diag.records.setItemText(0,'当前离线轨迹' if control else '请选择采样记录')
 def set_mode(self,mode):
  if mode==self.mode or mode not in (MODE_CONTROL,MODE_READONLY):
   self._refresh_mode_buttons();return
  if mode==MODE_CONTROL and self.worker:
   self._refresh_mode_buttons()
   self.msg.setText('请先断开只读监视，再切换至操控模式。')
   return
  self.pause()
  if mode==MODE_READONLY:
   self.jog_release()
   self.disconnect_bench(silent=True)
   self.stop_sim_anim()
   if self.sim.enabled:self.sim.disable()
   if self.editable() and self.source not in ('实机待机','实机操控'):self.offlinePose=(self.view.q.copy(),self.source)
  else:
   # Never seed offline controls from a live, frozen or historical reading.
   self.readPose=(self.view.q.copy(),self.source,self.detailBtn.isEnabled())
  self.mode=mode
  self._apply_mode()
  if self.tabs.currentWidget()==self.diag:self.diag.refresh()
  if mode==MODE_READONLY:
   self.set_ctrl_submode(0)
   q,source,details=self.readPose
   self.display(q,source)
   self.detailBtn.setEnabled(details and (source=='历史帧' or bool(getattr(self,'session',None))))
  else:
   self.display(*self.offlinePose)
   self.sim.sync_current(self.view.q)
   self.sync_cart_from_view()
   self.msg.setText('操控模式（离线模拟）   /   实机 TX 已锁（板载固件 J2/J3/J5/J6 极性与减速器相反，未改固件前禁发实机）。')
 def _refresh_mode_buttons(self):
  with QSignalBlocker(self.modeReadBtn),QSignalBlocker(self.modeCtrlBtn):
   self.modeReadBtn.setChecked(self.mode==MODE_READONLY)
   self.modeCtrlBtn.setChecked(self.mode==MODE_CONTROL)
 def set_ctrl_submode(self,idx):
  if idx and not self.can_control():return
  if idx==1 and self.sim.enabled and not self.sim.estop and self.view.q!=self.sim.current_q:
   self.display(self.sim.current_q,'操控模拟')
  self.deckStack.setCurrentIndex(idx)
  with QSignalBlocker(self.subJBtn),QSignalBlocker(self.subLBtn):
   self.subJBtn.setChecked(idx==0);self.subLBtn.setChecked(idx==1)
  if idx==1:self.sync_cart_from_view()
 def _refresh_sim_ui(self):
  if self.mode!=MODE_CONTROL:return
  live=self.bench is not None
  if live:
   self.hwBtn.setText('断开实机')
   self.hwBtn.setObjectName('hwLiveBtn')
   self.enableBtn.setText('使能(实机)')
   self.execJBtn.setText('执行 MoveJ（实机）')
   self.execLBtn.setText('MoveL（阶段1已锁）')
  else:
   self.hwBtn.setText('实机已锁')
   self.hwBtn.setObjectName('hwLockBtn')
   self.enableBtn.setText('使能(模拟)')
   self.execJBtn.setText('执行 MoveJ（模拟）')
   self.execLBtn.setText('逆解并执行 MoveL（模拟）')
  self.hwBtn.style().unpolish(self.hwBtn);self.hwBtn.style().polish(self.hwBtn)
  if self.sim.estop:
   self.status.setText('●  急停锁存' + (' · 实机失能' if live else ''))
   self.status.setStyleSheet('color:#ff8a80;font-weight:bold;')
  elif self.sim.enabled:
   self.status.setText('●  实机已使能' if live else '●  模拟使能')
   self.status.setStyleSheet('color:#a6f4c5;font-weight:bold;')
  else:
   self.status.setText('●  实机待机' if live else '●  操控失能')
   self.status.setStyleSheet('color:#f9dbaf;font-weight:bold;')
  self.enableBtn.setEnabled(not self.sim.estop and not self.sim.enabled)
  self.disableBtn.setEnabled(self.sim.enabled or live)
  self.resetEstopBtn.setEnabled(self.sim.estop)
  can_exec=self.sim.enabled and not self.sim.estop
  self.execJBtn.setEnabled(can_exec)
  self.execJBtn.setVisible(not live)
  self.execLBtn.setEnabled(can_exec and not live)
  self.subJBtn.setVisible(not live)
  self.subLBtn.setVisible(not live)
  self.subLBtn.setEnabled(not live)
  self.homeBtn.setVisible(not live)
  self.rest.setVisible(not live)
  self.trackCard.setVisible(not live)
  unlocked=not self.sim.estop
  jog_ok=(can_exec if live else self.editable())
  for s,b in self.ctrl:
   s.setVisible(not live)
   s.setEnabled(self.editable() and not live)
   b.setEnabled(self.editable())
   b.setReadOnly(live or not self.can_control())
  for jm,jp in self.jogBtns:
   jm.setEnabled(jog_ok);jp.setEnabled(jog_ok)
  self.jogStepBox.setEnabled(unlocked)
  if live:
   self.jtitle.setText('实机点动 · 同步控制')
   self.hint.setText('实机已使能 · 点按 − / + 步进，长按连续低速转动，松手即停并回读。' if can_exec else
                     '急停锁存中 · 请先点击“解急停”。' if self.sim.estop else
                     '实机待机 · 请先点“使能(实机)”，再用 − / + 点动电机。')
  for sp in self.cartSpins:sp.setEnabled(unlocked and not live)
  self.syncCartBtn.setEnabled(unlocked and not live)
  self.play.setEnabled(unlocked and not live);self.seek.setEnabled(unlocked and not live)
  self.points.copyBtn.setEnabled(self.editable() and not live)
  self.points.simRunBtn.setEnabled(can_exec and not live)
  self.points.runBtn.setEnabled(unlocked and not live)
  self.points.openBtn.setEnabled(unlocked and not live)
  prefix='[实机 COM4]' if live else '[离线模拟 · 未下发]'
  preview=self.sim.last_command or '待机'
  self.cmdPreview.setText(f'{prefix} {preview}')
 def toggle_bench_hw(self):
  if not self.can_control():return
  if self.bench is not None:
   self.disconnect_bench();return
  if QMessageBox.question(
   self,'解锁阶段 1 台架实机操控（COM4）',
   '将打开 COM4（115200 8N1）进入阶段 1 受控实机模式：\n'
   '1. 仅开放 !START 使能、!DISABLE 失能/急停、限速 ≤20% 的单步 MoveJ；\n'
   '2. 自动拦截零位移及 J6 与 J1–J5 混轴联动，MoveL 与点位连跑保持锁定；\n'
   '3. 原厂固件首次使能时会向驱动板零点转动，请确认电机外壳已固定、无机械干涉且手边可随时切断电机电源。\n\n'
   '确认连接并解锁实机操控吗？',
   QMessageBox.Yes|QMessageBox.No,QMessageBox.No
  )!=QMessageBox.Yes:return
  self.connect_bench(BenchSession())
 def connect_bench(self,session,settle_s=0.65):
  if not self.can_control() or self.worker or self.bench is not None:return False
  self.pause();self.stop_sim_anim()
  try:
   q=session.open(settle_s=settle_s)
  except Exception as exc:
   self.msg.setText(f'实机连接失败：{exc}')
   return False
  self.bench=session
  self.set_ctrl_submode(0)
  self.sim.estop=False;self.sim.enabled=False
  self.sim.sync_current(q)
  self.sim.last_command='#GETJPOS\\n'
  with QSignalBlocker(self.speedSlider):
   self.speedSlider.setRange(1,int(BENCH_MAX_SPEED_PCT))
   self.speedSlider.setValue(10)
  self.sim.set_speed(self.speedSlider.value());self.speedVal.setText(f'{self.speedSlider.value()}%')
  self.display(q,'实机待机')
  self._refresh_sim_ui()
  self._start_bench_sync(fast=False)
  self.msg.setText('已连接 COM4（阶段 1 台架实机模式 · 默认 10% 低速 · 急停直发 !DISABLE）。点“使能(实机)”后，可直接点按或长按各轴 − / + 同步点动！')
  return True
 def _start_bench_sync(self,fast=True):
  if self.bench is None:return
  self._benchStable=0
  interval=150 if fast else 600
  if self.benchSyncTimer.interval()!=interval:self.benchSyncTimer.setInterval(interval)
  if not self.benchSyncTimer.isActive():self.benchSyncTimer.start()
 def _stop_bench_sync(self):
  self.benchSyncTimer.stop();self._benchTarget=None;self._benchStable=0
 def disconnect_bench(self,silent=False):
  self.jog_release()
  self._stop_bench_sync()
  if self.bench is None:return
  s=self.bench;self.bench=None
  try:s.close()
  except Exception:pass
  self.sim.enabled=False;self.sim.estop=False
  with QSignalBlocker(self.speedSlider):
   self.speedSlider.setRange(1,100)
   self.speedSlider.setValue(int(SIM_DEFAULT_SPEED_PCT))
  self.sim.set_speed(SIM_DEFAULT_SPEED_PCT);self.speedVal.setText(f'{int(SIM_DEFAULT_SPEED_PCT)}%')
  if self.mode==MODE_CONTROL:
   self.display(*self.offlinePose)
   self.sim.sync_current(self.view.q)
   self._refresh_sim_ui()
   if not silent:self.msg.setText('已断开实机并发送失能，恢复离线模拟模式。')
 def bench_sync_readback(self):
  if self.bench is None:
   self._stop_bench_sync();return
  try:
   q=self.bench.read_joints()
  except Exception as exc:
   self.msg.setText(f'实机回读失败，已自动断开：{exc}')
   self.disconnect_bench(silent=True)
   return
  delta=max(abs(a-b) for a,b in zip(q,self.sim.current_q))
  self.sim.sync_current(q)
  if self.mode==MODE_CONTROL:
   self.display(q,'实机操控' if self.sim.enabled else '实机待机')
  if self._benchTarget is not None:
   ax,tgt=self._benchTarget
   reached=abs(q[ax]-tgt)<0.08
   if reached or delta<0.03:
    self._benchStable+=1
   else:
    self._benchStable=0
   if self._benchStable>=2 and self._jogActive is None:
    self.cmdPreview.setText(f'[实机到位] J{ax+1} = {q[ax]:.2f}°（目标 {tgt:.2f}°）')
    self._benchTarget=None;self._benchStable=0
    self.benchSyncTimer.setInterval(600)
  elif self._jogActive is None:
   self._benchStable=self._benchStable+1 if delta<0.03 else 0
   if self._benchStable>=3 and self.benchSyncTimer.interval()<600:
    self.benchSyncTimer.setInterval(600)
 def sim_speed_changed(self,v):
  if not self.can_control():return
  self.sim.set_speed(v);self.speedVal.setText(f'{v}%')
  if self.bench is not None:
   self.cmdPreview.setText(f'[实机 COM4] 点动速度已设为 {v}%（上限 {int(BENCH_MAX_SPEED_PCT)}%）')
   return
  if self.sim.enabled and not self.sim.estop and self.view.q!=self.sim.current_q:
   plan=plan_move_j(self.sim.current_q,self.view.q,self.sim.speed_pct)
   self.cmdPreview.setText(f'[预览] {plan.command or plan.reason}')
 def sim_enable(self):
  if not self.can_control():return False
  if self.bench is not None:
   if self.sim.estop:
    self.msg.setText('急停锁存中，请先点击“解急停”。');return False
   try:
    reply=self.bench.enable()
    q=self.bench.read_joints()
   except Exception as exc:
    self.msg.setText(f'实机使能失败，已断开：{exc}')
    self.disconnect_bench(silent=True);return False
   self.sim.enabled=True;self.sim.sync_current(q)
   self.sim.last_command=f'!START\\n · {reply}'
   self.display(q,'实机操控');self._refresh_sim_ui()
   self.msg.setText(f'实机已使能（!START → {reply}）。如需立刻松轴请点“急停”或“失能”。')
   self._start_bench_sync(fast=True)
   return True
  ok,msg=self.sim.enable(self.view.q)
  self.msg.setText(msg);self._refresh_sim_ui()
  return ok
 def _set_jog_step(self,text):
  try:self.jogStep=float(text.rstrip('°'))
  except ValueError:self.jogStep=2.0
 def jog_press(self,axis,sign):
  if not self.can_control() or self.sim.estop:return
  if self.bench is not None and not self.sim.enabled:
   self.msg.setText('请先点击“使能(实机)”再点动电机。');return
  self.pause();self.stop_sim_anim();self._stop_bench_sync()
  if self.jog_once(axis,sign):
   self._jogActive=(axis,sign)
   self.jogTimer.start()
 def _jog_repeat(self):
  if not self._jogActive or not self.can_control() or self.sim.estop:
   self.jog_release();return
  axis,sign=self._jogActive
  if self.bench is not None:
   if not self.sim.enabled:
    self.jog_release();return
   try:
    q=self.bench.read_joints()
   except Exception as exc:
    self.msg.setText(f'实机回读异常，已自动断开：{exc}')
    self.disconnect_bench(silent=True);return
   self.sim.sync_current(q)
   self.display(q,'实机操控')
   if self._benchTarget is not None and self._benchTarget[0]==axis:
    rem=abs(q[axis]-self._benchTarget[1])
    if rem>0.45 and (time.monotonic()-self._benchLastTx)<0.65:
     return
   hold_step=min(self.jogStep,1.0)
   if not self.jog_once(axis,sign,step=hold_step,base_override=q):
    self.jog_release()
   return
  if not self.jog_once(axis,sign):
   self.jog_release()
 def jog_once(self,axis,sign,step=None,base_override=None):
  if not self.can_control() or self.sim.estop:return False
  step_deg=self.jogStep if step is None else float(step)
  if self.bench is not None:
   if not self.sim.enabled:
    self.cmdPreview.setText('[实机未使能] 请先点击“使能(实机)”再点动电机。')
    self.msg.setText('请先点击“使能(实机)”再点动电机。');return False
   if base_override is None:
    try:
     base=self.bench.read_joints()
    except Exception as exc:
     self.msg.setText(f'实机回读异常，已自动断开：{exc}')
     self.disconnect_bench(silent=True);return False
    self.sim.sync_current(base)
    self.display(base,'实机操控')
   else:
    base=list(base_override)
  else:
   base=self.sim.current_q.copy() if self.sim.enabled else self.view.q.copy()
  lo,hi=LIMITS[axis]
  cmd_sign=sign*AXIS_SIGN[axis] if self.bench is not None else sign
  nxt=round(max(lo,min(hi,base[axis]+cmd_sign*step_deg)),2)
  if abs(nxt-base[axis])<=1e-4:
   if self.bench is not None and axis==2 and cmd_sign>0 and base[axis]>=hi-1e-4:
    msg='J3 主控原角已到固件上限 180°（因 J3 实机与固件反向，继续展开需翻转固件/驱动极性）'
   else:
    msg=f'J{axis+1} 已到达软件限位边界（{lo}° ~ {hi}°）。'
   if self.bench is not None:self.cmdPreview.setText(f'[实机限位] {msg}')
   self.msg.setText(msg);return False
  target=base.copy();target[axis]=nxt
  if self.bench is not None:
   try:
    wire,reply,spd=self.bench.move_j(base,target,self.sim.speed_pct)
   except ValueError as exc:
    self.cmdPreview.setText(f'[实机拦截] {exc}')
    self.msg.setText(str(exc));return False
   except Exception as exc:
    self.msg.setText(f'实机点动通信异常，已自动断开：{exc}')
    self.disconnect_bench(silent=True);return False
   shown=wire.decode('ascii').replace('\n','\\n')
   self._benchTarget=(axis,nxt);self._benchLastTx=time.monotonic()
   self.sim.last_command=f'{shown} · {reply}'
   dir_txt='+' if sign>0 else '−'
   self.cmdPreview.setText(f'[实机点动 · {spd:.0f}%] J{axis+1} {dir_txt} → 主控目标 {nxt:.2f}°（当前 {base[axis]:.2f}°）· {reply}')
   self.msg.setText(f'实机点动 J{axis+1} {dir_txt}：主控目标 {nxt:.2f}°，当前 {base[axis]:.2f}°（步长 {step_deg:g}°，速度 {spd:.0f}%）')
   self._start_bench_sync(fast=True)
   return True
  self.sim.sync_current(target)
  plan=plan_move_j(base,target,self.sim.speed_pct)
  self.sim.last_command=plan.command
  self.display(target,'操控模拟')
  self.cmdPreview.setText(f'[离线点动 · 未下发] {plan.command}')
  self.msg.setText(f'离线同步点动 J{axis+1} → {nxt:.2f}°（步长 {step_deg:g}°）')
  return True
 def jog_release(self):
  was_active=self._jogActive is not None or self.jogTimer.isActive()
  self.jogTimer.stop();self._jogActive=None
  if was_active and self.bench is not None and self.sim.enabled and not self.sim.estop:
   self._start_bench_sync(fast=True)
 def sim_disable(self):
  self.jog_release()
  self.stop_sim_anim();self._stop_bench_sync()
  if self.bench is not None:
   try:
    reply=self.bench.disable()
    self.sim.enabled=False
    self.sim.last_command=f'!DISABLE\\n · {reply}'
    try:
     q=self.bench.read_joints();self.sim.sync_current(q);self.display(q,'实机待机')
    except Exception:pass
    self._refresh_sim_ui()
    self.msg.setText(f'实机已失能（!DISABLE → {reply}）。')
    return True
   except Exception as exc:
    self.msg.setText(f'实机失能通信异常，请立刻切断电机电源！({exc})')
    self.disconnect_bench(silent=True);return False
  self.sim.sync_current(self.view.q)
  ok,msg=self.sim.disable()
  self.msg.setText(msg);self._refresh_sim_ui()
  return ok
 def sim_estop(self):
  self.jog_release()
  self.pause();self.stop_sim_anim();self._stop_bench_sync()
  if self.bench is not None:
   try:
    reply=self.bench.emergency_stop()
    self.sim.estop=True;self.sim.enabled=False
    self.sim.last_command=f'!DISABLE\\n · {reply}'
    self._refresh_sim_ui()
    self.msg.setText(f'实机急停已发送 !DISABLE（回执：{reply}）。软件回执不能替代物理断电！')
    return True
   except Exception as exc:
    self.sim.estop=True;self.sim.enabled=False
    self._refresh_sim_ui()
    self.msg.setText(f'实机急停发送失败，请立刻手动切断电机电源！({exc})')
    return False
  ok,msg=self.sim.emergency_stop(self.view.q)
  self.msg.setText(msg);self._refresh_sim_ui()
  return ok
 def sim_reset_estop(self):
  ok,msg=self.sim.reset_estop()
  if self.bench is not None:
   try:
    q=self.bench.read_joints();self.sim.sync_current(q);self.display(q,'实机待机')
   except Exception:pass
  else:
   self.sim.sync_current(self.view.q)
  self.msg.setText(msg);self._refresh_sim_ui()
  return ok
 def sync_cart_from_view(self):
  if self.can_control() and self.sim.estop:
   self.msg.setText('急停锁存中，请先点击“解急停”。');return
  base_q=self.sim.current_q if (self.can_control() and self.sim.enabled) else self.view.q
  if self.can_control() and self.sim.enabled and self.view.q!=base_q:
   self.display(base_q,'操控模拟')
  pose=controller_fk(base_q)
  for sp,val in zip(self.cartSpins,pose):
   with QSignalBlocker(sp):sp.setValue(val)
 def cart_jog(self,idx,sign):
  if not self.can_control():return
  if self.sim.estop:
   self.msg.setText('急停锁存中，请先点击“解急停”。');return
  step=5.0
  sp=self.cartSpins[idx]
  sp.setValue(max(sp.minimum(),min(sp.maximum(),sp.value()+sign*step)))
 def start_sim_move(self,target_q,duration_s,queue=None,from_q=None):
  if not self.can_control() or self.sim.estop or not self.sim.enabled:return
  self.pause()
  start_q=self.sim.current_q.copy() if from_q is None else list(from_q)
  dur=max(0.08,float(duration_s))
  self.simAnim={'start':start_q,'target':list(target_q),'t0':time.monotonic(),'dur':dur,'queue':list(queue or [])}
  self.view.moving=True;self.simTimer.start(30)
 def stop_sim_anim(self):
  self.simTimer.stop();self.simAnim=None;self.view.moving=False;self.view.update()
 def sim_tick(self):
  if not self.simAnim:self.stop_sim_anim();return
  if self.sim.estop or not self.sim.enabled:self.stop_sim_anim();return
  anim=self.simAnim
  u=min(1.0,(time.monotonic()-anim['t0'])/anim['dur'])
  q=[a+(b-a)*u for a,b in zip(anim['start'],anim['target'])]
  self.sim.sync_current(q)
  self.display(q,'操控模拟')
  if u>=1.0:
   nxt=anim['queue']
   if nxt:
    next_q,next_dur,next_cmd,next_wire=nxt.pop(0)
    self.sim.last_command=next_cmd;self.sim.last_wire=next_wire;self._refresh_sim_ui()
    self.start_sim_move(next_q,next_dur,nxt,from_q=q)
   else:
    self.stop_sim_anim();self.sync_cart_from_view()
    self.msg.setText('模拟执行完成（实机 TX 已锁定，未下发真实指令）')
 def sim_exec_j(self):
  if not self.can_control() or self.bench is not None:return
  target=[b.value() for _,b in self.ctrl]
  cur=self.sim.current_q.copy()
  plan=self.sim.prepare_move_j(cur,target)
  self._refresh_sim_ui();self.msg.setText(plan.reason)
  if plan.ok and not plan.noop:
   self.start_sim_move(plan.target_q,plan.duration_s,from_q=cur)
 def sim_exec_l(self):
  if not self.can_control():return
  if self.bench is not None:
   self.msg.setText('阶段 1 台架实机模式暂不开放 MoveL，请使用单步 MoveJ。');return
  target_pose=[sp.value() for sp in self.cartSpins]
  cur=self.sim.current_q.copy()
  ok,plan,msg=self.sim.prepare_move_l(cur,target_pose)
  self._refresh_sim_ui();self.msg.setText(msg)
  if ok and plan and not plan.noop:
   self.start_sim_move(plan.target_q,plan.duration_s,from_q=cur)
 def execute_points_sim(self,frames):
  if not self.can_control():
   self.msg.setText('只读模式不可执行模拟点位。');return False
  if self.bench is not None:
   self.msg.setText('阶段 1 台架实机模式锁定多点连跑，请先断开实机或改用单步 MoveJ。');return False
  if not self.sim.enabled or self.sim.estop:
   self.msg.setText('请先解除急停并点击“使能（模拟）”后再执行点位序列。');return False
  if len(frames)<1:
   self.msg.setText('没有可执行的点位。');return False
  self.tabs.setCurrentIndex(0)
  queue=[]
  start_q=self.sim.current_q.copy()
  cur=start_q.copy()
  for _,q in frames:
   plan=plan_move_j(cur,q,self.sim.speed_pct)
   if not plan.ok:
    self.msg.setText(plan.reason);return False
   if not plan.noop:
    queue.append((list(plan.target_q),plan.duration_s,plan.command,plan.wire_frame))
    cur=list(plan.target_q)
  if not queue:
   self.display(start_q,'操控模拟')
   self.msg.setText('所有点位相对当前使能位置均为零位移，无需执行。');return True
  first_q,first_dur,first_cmd,first_wire=queue.pop(0)
  self.sim.last_command=first_cmd;self.sim.last_wire=first_wire
  self._refresh_sim_ui()
  self.msg.setText(f'正在模拟执行 {len(queue)+1} 个点位（可随时点击急停中断）')
  self.start_sim_move(first_q,first_dur,queue,from_q=start_q)
  return True
 def page(self,i):
  if i in (1,2) and not self.can_control():
   self.tabs.setCurrentIndex(0);return
  if i:self.pause()
  if i==1:self.points.view.shell=self.view.shell;self.points.view.guides=self.view.guides;self.points.view.update()
  if i==3:self.diag.refresh()
 def toggle(self,key,x):
  setattr(self.view,key,x);self.view.update()
 def editable(self):
  return self.can_control() and not self.sim.estop and not self.view.frozen and self.source in ('离线','点位','示例','手动','操控模拟','实机待机','实机操控')
 def edit(self,i,v):
  if self.bench is not None:return
  if not self.editable():
   s,b=self.ctrl[i]
   with QSignalBlocker(s),QSignalBlocker(b):
    s.setValue(round(self.view.q[i]*100));b.setValue(self.view.q[i])
   if self.can_control() and self.sim.estop:
    self.msg.setText('急停锁存中，请先点击“解急停”。')
   return
  self.pause();self.stop_sim_anim();q=self.view.q.copy();q[i]=v
  plan=plan_move_j(self.sim.current_q,q,self.sim.speed_pct)
  self.cmdPreview.setText(f'[离线模拟 · 预览] {plan.command or plan.reason}')
  try:self.display(q,'操控模拟')
  except ValueError as exc:self.msg.setText(str(exc))
 def home(self):
  if not self.can_control():return
  if self.sim.estop:self.msg.setText('急停锁存中，请先点击“解急停”。');return
  self.pause();self.stop_sim_anim();self.display(HOME)
  if self.sim.enabled:
   plan=plan_move_j(self.sim.current_q,HOME,self.sim.speed_pct)
   self.cmdPreview.setText(f'[离线模拟 · 预览] {plan.command or plan.reason}')
  self.msg.setText('L 形示例   /   已载入目标预览（点击执行 MoveJ 移动，或仅离线观察）')
 def resting(self):
  if not self.can_control():return
  if self.sim.estop:self.msg.setText('急停锁存中，请先点击“解急停”。');return
  self.pause();self.stop_sim_anim();self.display(INIT)
  if self.sim.enabled:
   plan=plan_move_j(self.sim.current_q,INIT,self.sim.speed_pct)
   self.cmdPreview.setText(f'[离线模拟 · 预览] {plan.command or plan.reason}')
  self.msg.setText('收纳参考   /   主控启动缓存，已载入目标预览')
 def display(self,v,source='离线'):
  if self.worker and source!="主控缓存":return
  raw=source in ('主控缓存','历史帧','冻结')
  live_hw=source in ('实机待机','实机操控')
  if self.mode==MODE_READONLY and not raw and source!='示意姿态':return
  if not raw and not live_hw:require_pose(v)
  if not self.worker and self.mode==MODE_READONLY:
   self.status.setText('●  已断开' if source=='冻结' else '●  未连接')
   self.status.setStyleSheet('')
   self.msg.setText('只读模式   /   '+source+'，非实时回读。编辑姿态、点位或参数请切换至操控模式。')
  self.source=source
  if not raw:self.detailBtn.setEnabled(False)
  self.view.frozen=source=='冻结';self.view.q=list(v)
  self.view.source=source
  if self.can_control() and not self.sim.enabled and not self.sim.estop and self.bench is None:
   self.sim.sync_current(self.view.q)
  for i,((s,b),x,(a,c),(state,name)) in enumerate(zip(self.ctrl,v,LIMITS,self.states)):
   with QSignalBlocker(s),QSignalBlocker(b):
    k=round(x*100);s.setRange(min(k,a*100),max(k,c*100));s.setValue(k)
    b.setRange(min(x,a),max(x,c));b.setValue(x)
   s.setEnabled(self.editable() and self.bench is None)
   b.setEnabled(self.editable())
   state.setText(axis_state(i,x) if raw else name)
   note=f'J{i+1}  软件目标范围 {a}° 至 {c}°'
   if raw:
    note+=f'\n主控原角 {x:.2f}°  {limit_excess(i,x)}\n软件目标范围仅作参考，不能判定机械限位。'
   state.setToolTip(note)
   b.setStyleSheet('color:#a12519;background:#ffddd4' if x<a or x>c else
                   'color:#714412;background:#fff0ca' if raw and axis_state(i,x)=='临界' else '')
  self.points.copyBtn.setEnabled(self.editable())
  self.addBtn.setEnabled(self.editable() and not self.trackSource.startswith('导入'))
  pose=controller_fk(v)
  for b,x in zip(self.values,pose):b.setText(f'{x if abs(x)>.005 else 0:.2f}')
  text=warning(v,pose,readback=raw)
  if raw:
   if any(axis_state(i,x)=='临界' for i,x in enumerate(v)):
    text='临界值有约 ±0.005° 舍入误差。'+text
   text=('历史样本，非当前回读。' if source=='历史帧' else '逐轴反馈年龄未知，初值可能来自缺轴。')+text
  self.hint.setText(text or '回读角直映   /   关节范围按主控配置')
  title=source+' · 原始角' if raw else source
  self.jtitle.setText('实机点动 · 同步控制' if self.bench is not None else ('操控模式 · 模拟' if self.editable() else title))
  self.view.update()
 def reference(self):
  if self.view.ref is None and self.view.frozen:return
  self.view.ref=self.view.model_frames() if self.view.ref is None else None
  self.ref.setText('移除参考' if self.view.ref is not None else '设为参考');self.view.update()
 def selftest(self):
  self.pause()
  try:self.msg.setText(f'501 组正解对照通过   ·   最大位置差 {validate():.2e} mm   /   仅验证模型')
  except ValueError as e:self.msg.setText(str(e))
 def compare(self):
  if self.worker:
   if self.worker.stop.is_set() or self.view.frozen or not self.verify.isEnabled() or time.monotonic()-self.last>FRAME_AGE:return
   self.check_pending=True;self.diag.lastcheck='正在等待静态采样…';self.worker.check.set();self.verify.setEnabled(False);self.msg.setText('等待静态采样…')
  else:
   self.pause();self.display(historic,'历史帧')
   self.history=PoseCheck((),historic,observed,historic,(),'历史帧')
   self.msg.setText(self.history.result);self.detailBtn.setEnabled(True)
 def details(self):
  if self.source=='历史帧' and not self.worker:self.diag.show_detail(self.history)
  elif getattr(self,'session',None):self.diag.details(self.session)
 def progress(self):
  control=self.can_control()
  data=self.frames if control else self.log
  t=self.t if control else (data[-1][0] if data else 0)
  self.save.setEnabled(bool(data))
  with QSignalBlocker(self.seek):self.seek.setValue(round(10000*t/data[-1][0]) if data and data[-1][0] else 0)
  self.count.setText(f'{len(data)} 帧');self.duration.setText(f'{t:.1f} s')
 def pause(self):
  self.playTimer.stop();self.play.setText('播放');self.play.setIcon(transport_icon(False));self.view.moving=False;self.view.update()
 def _load_demo(self):
  self.trackSource="离线示例 · 非实测";self.frames=[(2*i,v.copy()) for i,v in enumerate([HOME,[35,22,72,30,25,60],[-25,15,110,-35,-40,-65],HOME])]
 def demo(self):
  if not self.can_control():return
  if self.sim.estop:self.msg.setText('急停锁存中，请先点击“解急停”。');return
  self.pause();self.stop_sim_anim();self._load_demo();self.showtime(0)
 def add(self):
  if not self.editable():return
  require_pose(self.view.q)
  if self.trackSource.startswith('导入'):
   self.msg.setText('请先清空导入轨迹，再记录离线关键帧。');return
  self.pause();self.trackSource="离线编辑 · 关键帧";self.t=self.frames[-1][0]+2 if self.frames else 0;self.frames.append((self.t,self.view.q.copy()));self.progress()
 def clear(self):
  if not self.can_control():return
  if self.sim.estop:self.msg.setText('急停锁存中，请先点击“解急停”。');return
  self.pause();self.stop_sim_anim();self.trackSource="离线轨迹";self.frames=[];self.t=0;self.progress();self.home()
 def start(self):
  if not self.can_control():return
  if self.sim.estop:self.msg.setText('急停锁存中，请先点击“解急停”后再回放轨迹。');return
  self.stop_sim_anim()
  if self.playTimer.isActive():self.pause();return
  if len(self.frames)<2:self.msg.setText('播放至少需要两个关键帧');return
  if self.t>=self.frames[-1][0]:self.t=0
  self.startTime=time.monotonic()-self.t;self.play.setText('暂停');self.play.setIcon(transport_icon(True));self.view.moving=True;self.playTimer.start(32)
 def tick(self):
  if not self.can_control() or self.sim.estop or not self.playTimer.isActive() or not self.frames:
   self.pause();return
  self.showtime(time.monotonic()-self.startTime)
  if self.t>=self.frames[-1][0]:self.pause()
 def scrub(self,value):
  if not self.can_control() or self.sim.estop:return
  self.pause();self.stop_sim_anim()
  if self.frames:self.showtime(value*self.frames[-1][0]/10000)
 def showtime(self,t):
  if not self.can_control() or self.sim.estop or not self.frames:return
  self.t=max(0,min(t,self.frames[-1][0]));i=bisect.bisect_left(self.frames,self.t,key=lambda p:p[0])
  a,x=self.frames[max(0,i-1)];b,y=self.frames[i];u=(self.t-a)/(b-a or 1)
  q_now=y if u==1 else [v+(w-v)*u for v,w in zip(x,y)]
  if self.sim.enabled:self.sim.sync_current(q_now)
  self.display(q_now,'导入 CSV' if self.trackSource.startswith('导入') else '离线');self.progress()
 def import_record(self):
  path=QFileDialog.getOpenFileName(self,'导入原始记录','','只读记录 (*.csv)')[0]
  if not path:return
  try:data=load_csv(path,diagnostic=True)
  except (ValueError,OSError,OverflowError,csv.Error):
   QMessageBox.warning(self,'载入失败','需要单调递增时间及六个有限角度。');return
  session={'name':Path(path).stem,'data':data,'checks':[],'instance':'','reason':'导入记录 · 非实时','summary':'仅供分析，不可采点'}
  self.sessions.append(session);self.diag.add_session(session)
 def importCSV(self):
  if not self.can_control():return
  self.pause();path=QFileDialog.getOpenFileName(self,'导入轨迹','','轨迹 (*.csv)')[0]
  if not path:return
  try:self.frames=load_csv(path);self.trackSource="导入 CSV · 离线数据";self.showtime(0);self.msg.setText('已导入轨迹，仅离线回放')
  except (ValueError,OSError,OverflowError,csv.Error) as exc:self.msg.setText(str(exc) if any(k in str(exc) for k in ('越界','表头','时间')) else 'CSV 格式错误，需递增时间加六个角度')
 def exportCSV(self):
  if not self.can_control():
   if self.log:self.diag.export_raw(self.session)
   return
  data=self.frames
  if not data:self.msg.setText('没有可导出的数据');return
  rows=raw_rows(data);count=len(data)
  path=QFileDialog.getSaveFileName(self,'保存轨迹','rimi.csv','轨迹 (*.csv)')[0]
  if path:
   try:
    with open(path,'w',newline='',encoding='utf-8') as f:
     w=csv.writer(f);w.writerow(['time_s']+['J%d_deg'%i for i in range(1,7)])
     w.writerows(rows)
    self.msg.setText('已保存 '+str(count)+' 帧')
   except OSError:self.msg.setText('写入失败，请检查文件是否被占用')
 def connect(self):
  if self.worker:self.stop();return
  if self.mode==MODE_CONTROL:
   self.msg.setText('请先切换至“只读模式”，再连接 COM4 实时还原姿态。');return
  self.pause()
  if QMessageBox.question(self,'只读监视 COM4','首次核对关节与位姿，随后只读轮询。串口打开可能复位设备，换行可能结束主控残存指令。\n请确保没有其他接口发令，独立防止误动并支撑负载，清空运动范围且能立即断电。\n断开监视不会停止电机。是否确认连接？',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
  self.begin(Monitor())
 def begin(self,worker):
  if self.worker or self.mode!=MODE_READONLY:return
  self.pause()
  self.check_pending=False;self.diag.lastcheck='等待首次三帧核对';self.detailBtn.setEnabled(False)
  self.previous=(self.view.q.copy(),self.source)
  self.worker=worker;self.last=0;self.log=Frames();self._apply_mode()
  self.session={'name':datetime.now().astimezone().isoformat(timespec='seconds'),'data':self.log,'checks':[],'reason':'监视中','instance':'','epoch':time.monotonic(),'packets':()}
  self.sessions.append(self.session);self.diag.add_session(self.session)
  self.view.frozen=True;self.view.update();self.status.setText('●  正在连接');self.connectBtn.setText('断开监视')
  self.verify.setText('核对缓存');self.verify.setEnabled(False);self.jtitle.setText('等待核对')
  self.msg.setText('正在核对 COM4 身份…');self.hint.setText('无法判断各轴在线或使能状态')
  self.diag.refresh()
  worker.frame.connect(self.receive);worker.finished.connect(self.finish);self.watch.start(250);worker.start()
 def receive(self,frame):
  if not self.worker or self.worker.stop.is_set():return
  if self.sender() is not None and self.sender() is not self.worker:return
  stamp,q,test=frame
  if time.monotonic()-stamp>FRAME_AGE:self.stop('数据过期');return
  if not self.last:
   self.epoch=test[2] if test else stamp
   self.session['epoch']=self.epoch;self.session['instance']=str(self.worker.instance)
  if test:
   q0,pose,first,middle,packets,initial=test
   self.check_pending=False
   group=PoseCheck((first-self.epoch,middle-self.epoch,stamp-self.epoch),q0,pose,q,packets,'首次核对' if initial else '手动核对')
   self.session['checks'].append(group)
   self.detailBtn.setEnabled(True)
   self.diag.lastcheck=group.result;self.msg.setText(group.result)
   if group.mismatch or group.moving:
    if group.mismatch or initial:
     self.stop('疑似错帧，已隔离' if group.mismatch else '首次采样变化，无法核对')
    else:
     self.verify.setEnabled(True);self.diag.progress()
    return
   self.log.append((first-self.epoch,q0))
  elif not self.last:
   self.stop('缺少首次三帧核对');return
  self.verify.setEnabled(not self.check_pending)
  self.status.setText('●  只读监视');self.last=stamp;self.log.append((stamp-self.epoch,q))
  self.display(q,'主控缓存');self.progress()
  if len(self.log)>=50000:self.stop('已保存到内存上限 50000 帧，请导出')
  if self.tabs.currentIndex()==3 and self.diag.selected() is self.session:
   if test or len(self.log)<5000 or len(self.log)%5==0:self.diag.refresh()
 def timeout(self):
  w=self.worker
  if not w or w.stop.is_set() or w.isFinished():return
  now=time.monotonic()
  if now>w.deadline+.10:self.stop(w.phase+'超时');return
  if self.last and now-self.last>FRAME_AGE and not self.view.frozen:
   self.verify.setEnabled(False);self.view.frozen=True;self.view.update()
   self.status.setText('●  等待完整帧')
  if self.tabs.currentIndex()==3:self.diag.progress()
 def stop(self,why='已停止监视'):
  if not self.worker or self.worker.stop.is_set():return
  self.worker.reason=why;self.worker.stop.set();self.connectBtn.setEnabled(False);self.verify.setEnabled(False)
  self.view.frozen=True;self.view.update();self.status.setText('●  断开中');self.diag.progress()
 def finish(self):
  self.watch.stop()
  w=self.worker;self.worker=None;self.connectBtn.setText('只读连接')
  self._apply_mode()
  self.verify.setEnabled(True);self.verify.setText('历史帧校验')
  self.session['reason']=w.reason
  self.session['packets']=tuple(w.recent)
  self.session['instance']=str(w.instance or '')
  if self.check_pending:self.diag.lastcheck='核对未完成'
  self.check_pending=False
  self.session['summary']=self.diag.lastcheck
  if self.log:self.display(self.log[-1][1],'冻结')
  else:self.display(*self.previous)
  self.detailBtn.setEnabled(bool(self.session['packets'] or self.session['checks']))
  self.diag.refresh();self.msg.setText(w.reason+'  /  断开监视不会停止电机');w.deleteLater()
 def hideEvent(self,e):
  self.jog_release();super().hideEvent(e)
 def closeEvent(self,e):
  self.jog_release()
  self.disconnect_bench(silent=True)
  self.stop_sim_anim()
  if self.worker:
   self.worker.stop.set()
   if not self.worker.wait(2500):e.ignore();return
  e.accept()
def app():
 a=QApplication(sys.argv)
 a.setApplicationName('rimi');a.setApplicationVersion('2.6')
 for f in ('msyh.ttc','msyhbd.ttc','consola.ttf','consolab.ttf'):
  QFontDatabase.addApplicationFont(os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts',f))
 a.setFont(QFont('Microsoft YaHei UI',10))
 a.setStyleSheet((ROOT/'style.qss').read_text(encoding='utf8'))
 return a
if __name__=='__main__':
 a=app();window=Studio()
 if '--preview' in sys.argv:
  window.grab().save('preview.png');window.shell.click();window.grab().save('bare.png');window.shell.click();window.reference();window.compare();window.grab().save('comparison.png')
  window.reference();window.set_mode(MODE_CONTROL);window.demo()
  for i,(_,q) in enumerate(window.frames):
   window.points.table.setCurrentCell(i,0);window.points.set_angles(q);window.points.store()
  for i,name in enumerate(['points','lab','diagnostics'],1):
   window.tabs.setCurrentIndex(i);a.processEvents();window.grab().save(name+'.png')
 else:
  screen=a.primaryScreen().availableGeometry();window.resize(min(1360,screen.width()-25),min(850,screen.height()-55));window.show();sys.exit(a.exec())
