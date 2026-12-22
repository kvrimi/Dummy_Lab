"""Qt pages for offline motor experiments, teach points and read-only diagnostics."""
import csv,json,math,time
from pathlib import Path
from PySide6.QtWidgets import (QWidget,QLabel,QFrame,QHBoxLayout,QVBoxLayout,QFormLayout,
    QPushButton,QComboBox,QSpinBox,QDoubleSpinBox,QFileDialog,QTableWidget,QHeaderView,
    QTableWidgetItem,QAbstractItemView,QMessageBox,QSizePolicy,QScrollArea)
from PySide6.QtCore import Qt,QPointF,QRectF,QTimer,QSignalBlocker
from PySide6.QtGui import QColor,QPainter,QPen,QPainterPath
from control_lab import DEFAULT,FIELDS,simulate
from reference_fk import fk,candidate
from viewport import View
from finish import Panel
AXES=['J1','J2','J3','J4','J5','J6']
COLORS=['#06745f','#6840cb','#bb5616','#225cd6','#ae2b62','#564956']

def lbl(text,name=''):
    w=QLabel(text);w.setObjectName(name);return w
def btn(name,callback,primary=False):
    w=QPushButton(name);w.setCursor(Qt.PointingHandCursor)
    if primary:w.setObjectName('primary')
    w.clicked.connect(lambda _:callback());return w
class Combo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor('#514562'),1.5))
        x,y=self.width()-13,self.height()/2
        p.drawLine(QPointF(x-4,y-2),QPointF(x,y+2))
        p.drawLine(QPointF(x,y+2),QPointF(x+4,y-2))
        p.end()

def combo(items):
    c=Combo();c.addItems(items);return c
def line(*items):
    l=QHBoxLayout();l.setSpacing(8)
    for i in items:
        if i is None:l.addStretch()
        else:l.addWidget(i)
    return l
def card(layout,stretch=0,tint=False):
    f=Panel('glass') if tint else QFrame();f.setObjectName('glass' if tint else 'card');layout.addWidget(f,stretch)
    l=QVBoxLayout(f);l.setContentsMargins(16,12,16,12);l.setSpacing(10);return l
def wrap(text,style='muted'):
    l=lbl(text,style);l.setWordWrap(True);return l
def table(names,rows):
    t=QTableWidget(rows,len(names));t.setHorizontalHeaderLabels(names)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.verticalHeader().hide();t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setSelectionBehavior(QAbstractItemView.SelectRows);t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setAlternatingRowColors(True);return t
def put(t,i,values):
    for k,value in enumerate(values):
        c=QTableWidgetItem(str(value));c.setTextAlignment(Qt.AlignCenter);t.setItem(i,k,c)
def savecsv(parent,default,head,rows):
    path=QFileDialog.getSaveFileName(parent,'保存曲线数据',default,'CSV (*.csv)')[0]
    if not path:return
    try:
        with open(path,'w',newline='',encoding='utf-8-sig') as f:
            writer=csv.writer(f);writer.writerow(head);writer.writerows(rows)
    except OSError as e:QMessageBox.warning(parent,'保存失败',str(e))

class Graph(QWidget):
    def __init__(self):
        super().__init__();self.setMinimumHeight(112);self.setMouseTracking(True)
        self.x=[];self.series=[];self.hover=None
    def plot(self,title,x,series):
        self.title=title;self.x=x;self.series=series;self.update()
    def mouseMoveEvent(self,e):
        self.hover=e.position().x();self.update()
    def leaveEvent(self,e):
        self.hover=None;self.update()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        try:
            if not len(self.x):p.drawText(self.rect(),Qt.AlignCenter,'暂无采样');return
            a,b=self.x[0],self.x[-1]
            low=min(min(y) for _,y,_ in self.series);high=max(max(y) for _,y,_ in self.series)
            pad=max(.1,(high-low)*.1);low-=pad;high+=pad
            left=78;w=self.width()-left-28;h=self.height()-66
            def X(t):return left+(t-a)*w/(b-a or 1)
            def Y(v):return 33+h*(high-v)/(high-low)
            p.setPen(QColor('#262332'));p.drawText(0,17,self.title)
            offset=self.width()-4
            for name,_,color in self.series[::-1]:
                offset-=p.fontMetrics().horizontalAdvance(name)+26
                p.setPen(QColor(color));p.drawText(offset,17,'● '+name)
            for j in range(5):
                y=33+j*h/4
                p.setPen(QColor('#d5cfdf'));p.drawLine(QPointF(left,y),QPointF(left+w,y))
                p.setPen(QColor('#61596c'));p.drawText(QRectF(0,y-11,left-8,22),Qt.AlignRight|Qt.AlignVCenter,f'{high-j*(high-low)/4:.5g}')
            for j in range(6):
                x=left+j*w/5
                p.drawText(QRectF(x-36,h+38,72,23),Qt.AlignCenter,f'{a+j*(b-a)/5:.2f}s')
            for name,y,color in self.series:
                path=QPainterPath();path.moveTo(X(a),Y(y[0]))
                for t,v in zip(self.x,y):path.lineTo(X(t),Y(v))
                p.setPen(QPen(QColor(color),2));p.drawPath(path)
                if len(y)==1:p.drawEllipse(QPointF(X(a),Y(y[0])),3,3)
            if self.hover is not None and left<=self.hover<=left+w:
                i=min(range(len(self.x)),key=lambda n:abs(X(self.x[n])-self.hover))
                x=X(self.x[i]);p.setPen(QPen(QColor('#5f758a'),1,Qt.DashLine))
                p.drawLine(QPointF(x,32),QPointF(x,h+33))
                text=f'{self.x[i]:.3f}s  '+'    '.join(f'{s} {v[i]:.2f}' for s,v,_ in self.series)
                width=p.fontMetrics().horizontalAdvance(text)+18
                box=QRectF(max(0,min(x+6,self.width()-width)),36,width,26)
                p.fillRect(box,QColor('#262332'));p.setPen(Qt.white);p.drawText(box,Qt.AlignCenter,text)
        finally:p.end()

class Lab(QWidget):
    def __init__(self):
        super().__init__();self.profiles=[DEFAULT.copy() for _ in AXES];self.refs=[None]*6
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
        outer=QHBoxLayout(self);outer.setContentsMargins(16,0,16,16);outer.setSpacing(14)
        col=QVBoxLayout();outer.addLayout(col,3);left=card(col,1,tint=True)
        self.axis=combo(AXES);self.mode=combo(['位置 DCE','速度 PID'])
        left.addLayout(line(lbl('离线调参','heading'),None,self.axis,self.mode))
        self.fields={};self.labels={}
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.NoFrame)
        body=QWidget();body.setObjectName('fields');form=QFormLayout(body)
        form.setContentsMargins(1,5,10,5);form.setVerticalSpacing(9);form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        for key,(name,lo,hi) in FIELDS.items():
            n=QSpinBox();n.setButtonSymbols(QSpinBox.NoButtons);n.setRange(lo,hi);n.setKeyboardTracking(False);n.setValue(DEFAULT[key])
            n.valueChanged.connect(lambda val,k=key:self.changed(k,val))
            self.fields[key]=n;self.labels[key]=lbl(name)
            form.addRow(self.labels[key],n)
        scroll.setWidget(body);left.addWidget(scroll,1);self.form=form
        left.addLayout(line(btn('恢复本轴示例',self.reset),None,btn('载入方案',self.load),btn('保存六轴',self.save,True)))
        left.addWidget(wrap('仅保存本地 JSON。参数均为参考示例，未读取电机。','note'))
        col=QVBoxLayout();outer.addLayout(col,7)
        top=card(col,1)
        self.title=lbl('','heading');self.compare=btn('记录对照',self.capture)
        top.addLayout(line(self.title,None,self.compare,btn('清除对照',self.forget),btn('导出曲线',self.export)))
        self.desc=wrap('');top.addWidget(self.desc)
        self.graph=Graph();self.current=Graph();top.addWidget(self.graph,5);top.addWidget(self.current,4)
        self.metrics=wrap('','result');top.addWidget(self.metrics)
        self.info=wrap('','note');col.addWidget(self.info)
        self.axis.currentIndexChanged.connect(self.reload);self.mode.currentIndexChanged.connect(self.reload);self.reload()
    def key(self):return self.axis.currentIndex()
    def changed(self,k,v):
        if not self.isEnabled():
            with QSignalBlocker(self.fields[k]):self.fields[k].setValue(self.profiles[self.key()][k])
            return
        self.profiles[self.key()][k]=v;self.timer.start(120)
    def reload(self):
        velocity=self.mode.currentIndex()==1
        for k,n in self.fields.items():
            hidden=(k in ('kp','ki','kd','kv','distance')) if velocity else k in ('vp','vi','vd')
            self.form.setRowVisible(n,not hidden)
            with QSignalBlocker(n):n.setValue(self.profiles[self.key()][k])
        self.reloadInfo();self.refresh()
    def reloadInfo(self):
        speed=self.mode.currentIndex()
        self.desc.setText('速度误差进入比例、积分和差分项。参考斜坡按加速度增长。' if speed else '位置误差进入 Kp、Ki，速度误差进入 Kd、Kv。Kv 与 Ki 一起累积。')
        self.info.setText('20 kHz 简化惯量模型，仅供离线比较，无法预测真机稳定性。'+(' 当前 COM4 查询不含速度 PID。' if speed else ' USB ASCII 仅有 Kp、Ki、Kd 设置，Kv 属于 Native 接口。程序不读写增益。'))
    def refresh(self):
        self.timer.stop();j=self.key();speed=bool(self.mode.currentIndex())
        self.title.setText(f'J{j+1}   /   '+self.mode.currentText()+'   ·   离线实验')
        self.rows,stats=simulate(self.profiles[j],speed)
        x,ref,y,err,amps=map(list,zip(*self.rows))
        lines=[('目标',ref,COLORS[1]),('模拟响应',y,COLORS[0])]
        currents=[('模拟电流',amps,COLORS[0])]
        if self.refs[j] is not None:
            base,_=simulate(self.refs[j],speed)
            lines.append(('对照响应',[r[2] for r in base],COLORS[2]))
            currents.append(('对照电流',[r[4] for r in base],COLORS[2]))
        self.graph.plot('速度  /  计数每秒' if speed else '位置  /  计数',x,lines)
        self.current.plot('电流指令  /  mA',x,currents)
        peak,end,amp,sat,over,reached=stats
        self.metrics.setText(f'最大跟踪误差 {peak:.2f}     末帧误差 {end:.2f}     峰值 {amp} mA     限幅 {sat:.1f}%     '+(f'超调量 {over:.2f}' if reached else '参考尚未到达目标'))
    def capture(self):
        self.refs[self.key()]=self.profiles[self.key()].copy();self.refresh()
    def forget(self):
        self.refs[self.key()]=None;self.refresh()
    def reset(self):
        if not self.isEnabled():return
        self.profiles[self.key()]=DEFAULT.copy();self.reload()
    def export(self):
        self.refresh();key='speed_counts_s' if self.mode.currentIndex() else 'position_counts'
        savecsv(self,f'J{self.key()+1}_offline_{key}.csv',['time_s','target_'+key,'sim_'+key,'error','sim_mA'],self.rows)
    def save(self):
        save_json(self,'profiles',self.profiles)
    def load(self):
        if not self.isEnabled():return
        data=read_json(self,'profiles')
        if data is None:return
        try:self.apply(data)
        except ValueError:QMessageBox.warning(self,'载入失败','需要完整的六轴参数，数值必须为范围内整数。')
    def apply(self,data):
        if not self.isEnabled():return
        if not isinstance(data,list) or len(data)!=6:raise ValueError()
        for row in data:
            if not isinstance(row,dict) or row.keys()!=DEFAULT.keys():raise ValueError()
            for k,v in row.items():
                if type(v) is not int or not FIELDS[k][1]<=v<=FIELDS[k][2]:raise ValueError()
        self.profiles=[r.copy() for r in data];self.refs=[None]*6;self.reload()

def save_json(parent,name,data):
    path=QFileDialog.getSaveFileName(parent,'保存到本地','rimi_'+name+'.json','JSON (*.json)')[0]
    if not path:return
    try:Path(path).write_text(json.dumps({'format':'HGL-'+name+('-2' if name=='points' else '-1'),'data':data},ensure_ascii=False,indent=2),encoding='utf8')
    except OSError as e:QMessageBox.warning(parent,'保存失败',str(e))
def read_json(parent,name):
    path=QFileDialog.getOpenFileName(parent,'载入本地文件','','JSON (*.json)')[0]
    if not path:return
    try:
        if Path(path).stat().st_size>1000000:raise ValueError()
        obj=json.loads(Path(path).read_text(encoding='utf-8-sig'))
        if obj['format']=='HGL-points-2' and name=='points':
            if not isinstance(obj['data'],dict):raise ValueError()
        elif obj['format']!='HGL-'+name+'-1' or obj['data'] is None:raise ValueError()
        return obj['data']
    except (OSError,ValueError,KeyError,TypeError,RecursionError):
        QMessageBox.warning(parent,'载入失败','文件无效或不是当前页的方案。')
