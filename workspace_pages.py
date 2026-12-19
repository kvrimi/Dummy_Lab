"""Local pose library and read-only diagnostics."""
import math,time
from PySide6.QtCore import Qt,QSignalBlocker
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QDoubleSpinBox,QMessageBox
from panels import (lbl,btn,combo,card,wrap,line,table,put,View,Graph,AXES,COLORS,
                    save_json,read_json,savecsv)
from reference_fk import fk,candidate

class Points(QWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.data=[None]*8
        layout=QHBoxLayout(self);layout.setSpacing(14)
        c=QVBoxLayout();layout.addLayout(c,4);panel=card(c,1)
        self.title=lbl('点位 A','heading');panel.addLayout(line(self.title,None,btn('复制当前姿态',self.capture)))
        self.view=View();self.view.setMinimumSize(290,220);panel.addWidget(self.view,1)
        self.xyz=wrap('','result');panel.addWidget(self.xyz)
        self.spins=[]
        for offset in (0,3):
            row=line()
            for i in range(offset,offset+3):
                s=QDoubleSpinBox();s.setRange(-3600,3600);s.setDecimals(2);s.setKeyboardTracking(False)
                s.setButtonSymbols(QDoubleSpinBox.NoButtons);s.setMinimumWidth(63);s.valueChanged.connect(self.draw)
                row.addWidget(lbl(AXES[i]));row.addWidget(s,1);self.spins.append(s)
            panel.addLayout(row)
        self.seconds=QDoubleSpinBox();self.seconds.setRange(.1,600);self.seconds.setValue(2);self.seconds.setSuffix(' s')
        panel.addLayout(line(lbl('到达用时'),self.seconds,None,btn('保存到选中行',self.store,True)))
        c=QVBoxLayout();layout.addLayout(c,6);panel=card(c,1)
        panel.addLayout(line(lbl('点位库   /   A – H','heading'),None,btn('载入点位',self.load),btn('保存点位',lambda:save_json(self,'points',self.data))))
        self.table=table(['点','秒',*AXES],8);self.table.verticalHeader().setDefaultSectionSize(39);panel.addWidget(self.table,1)
        self.openBtn=btn('预览选中点',self.preview)
        self.runBtn=btn('生成并回放',self.run,True)
        panel.addLayout(line(btn('上移',lambda:self.move(-1)),btn('下移',lambda:self.move(1)),btn('清除',self.remove),None,self.openBtn,self.runBtn))
        self.notice=wrap('复制姿态后可修改各轴，再保存到选中行。','result');panel.addWidget(self.notice)
        c.addWidget(wrap('按 A–H 顺序跳过空行，首点从 0 秒开始。回放会替换仿真页轨迹。仅在本地插值，不向设备发送点位。','note'))
        self.table.currentCellChanged.connect(lambda *_:self.select())
        self.update_table(0)
    def index(self):return max(0,self.table.currentRow())
    def update_table(self,index):
        with QSignalBlocker(self.table):
            for i,item in enumerate(self.data):
                put(self.table,i,[chr(65+i)]+([f'{n:.2f}' for n in item] if item else ['—']*7))
            self.table.setCurrentCell(index,0)
        self.select()
    def select(self):
        i=self.index();item=self.data[i];self.title.setText('点位 '+chr(65+i)+('  ·  草稿' if not item else ''))
        self.seconds.setValue(item[0] if item else 2)
        self.set_angles(item[1:] if item else [0,0,90,0,0,0])
    def set_angles(self,q):
        for n,v in zip(self.spins,q):
            with QSignalBlocker(n):n.setValue(v)
        self.draw()
    def draw(self):
        q=[n.value() for n in self.spins];self.view.q=q;self.view.update()
        p=[v if abs(v)>=.005 else 0 for v in fk(q,candidate)]
        self.xyz.setText('   '.join(f'{k} {x:.2f}' for k,x in zip(['X','Y','Z'],p))+' mm\n'+'   '.join(f'{k} {x:.2f}°' for k,x in zip(['RX','RY','RZ'],p[3:])))
    def capture(self):
        if self.owner.view.frozen or (self.owner.worker and time.monotonic()-self.owner.last>1.6):self.notice.setText('当前数据已冻结，不能作为实时姿态采集。');return
        self.set_angles(self.owner.view.q);self.notice.setText('已复制至草稿，点击保存到选中行后生效。')
    def store(self):
        i=self.index();self.data[i]=[self.seconds.value(),*self.view.q];self.update_table(i)
        self.notice.setText('已记录点位 '+chr(65+i)+'。关闭程序前请保存点位文件。')
    def move(self,delta):
        i=self.index();j=i+delta
        if 0<=j<len(self.data):
            self.data[i],self.data[j]=self.data[j],self.data[i];self.update_table(j)
    def remove(self):
        i=self.index();self.data[i]=None;self.update_table(i)
    def preview(self):
        item=self.data[self.index()]
        if self.owner.worker:return
        if item is None:self.notice.setText('请先保存该点。');return
        self.owner.pause();self.owner.display(item[1:]);self.owner.tabs.setCurrentIndex(0)
    def trajectory(self):
        t=0;frames=[]
        for item in self.data:
            if item:
                if frames:t+=item[0]
                frames.append((t,item[1:]))
        return frames
    def run(self):
        if self.owner.worker:return
        frames=self.trajectory()
        if len(frames)<2:self.notice.setText('至少保存两个点位后才能回放。');return
        if self.owner.frames and QMessageBox.question(self,'替换离线轨迹','这会替换当前轨迹，未导出的采样也会被替换。继续吗？',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        self.owner.pause();self.owner.trackSource='离线点位 · 插值回放';self.owner.frames=frames;self.owner.tabs.setCurrentIndex(0);self.owner.showtime(0);self.owner.start()
    def load(self):
        data=read_json(self,'points')
        if data is None:return
        try:self.apply(data)
        except (ValueError,OverflowError):self.notice.setText('文件无效。需要 8 行，每行为空或包含用时及六个角度。')
    def apply(self,data):
        if not isinstance(data,list) or len(data)!=8:raise ValueError()
        for r in data:
            if r is None:continue
            if not isinstance(r,list) or len(r)!=7 or not all(type(n) in (int,float) and math.isfinite(n) for n in r):raise ValueError()
            if not .1<=r[0]<=600 or any(abs(x)>3600 for x in r[1:]):raise ValueError()
        self.data=data;self.update_table(0);self.notice.setText('已载入本地点位。')

class Diagnostics(QWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.snapshot=[];self.lastcheck='尚未核对';self.source='离线轨迹'
        outer=QHBoxLayout(self);outer.setSpacing(14)
        left=QVBoxLayout();outer.addLayout(left,7);panel=card(left,1)
        self.heading=lbl('关节曲线','heading');self.axis=combo(['全部关节',*AXES]);self.kind=combo(['角度 / °','差分速度 / °/s'])
        self.window=combo(['近 10 秒','近 30 秒','全部时间']);self.window.setCurrentIndex(2)
        self.csv=btn('导出数据',self.export)
        panel.addLayout(line(self.heading,None,self.axis,self.kind,self.window,self.csv))
        self.graph=Graph();panel.addWidget(self.graph,1)
        self.summary=wrap('','result');panel.addWidget(self.summary)
        self.table=table(['关节','最后角度 °','最小 °','最大 °','变化量 °','最后速度 °/s'],6)
        self.table.setMaximumHeight(228);self.table.setMinimumHeight(181);self.table.verticalHeader().setMinimumSectionSize(20);self.table.verticalHeader().setSectionResizeMode(self.table.verticalHeader().ResizeMode.Stretch)
        panel.addWidget(self.table)
        for box in [self.axis,self.kind,self.window]:box.currentIndexChanged.connect(self.refresh)
        right=QVBoxLayout();outer.addLayout(right,3)
        card1=card(right);card1.addWidget(lbl('数据来源','heading'));self.status=wrap('','result');card1.addWidget(self.status)
        self.query=btn('核对主控位姿',self.request,True);card1.addWidget(self.query)
        self.report=wrap('尚未核对');card1.addWidget(self.report)
        card2=card(right,1);card2.addWidget(lbl('接口核查','heading'))
        for title,body in [
            ('只读反馈','COM4  ·  115200  ·  8N1\nGETJPOS  关节角\nGETLPOS  末端位姿'),
            ('位置 DCE','两份候选主控均有 Kp、Ki、Kd 设置格式。仅 RTX 30v2 检出 Kv、单轴速度、加速度及电流限制格式。'),
            ('未验证项目','驱动使能状态、单轴在线、实际增益和电流均无可靠回读。固件版本未自动识别。')]:
            card2.addWidget(lbl(title,'result'));card2.addWidget(wrap(body))
        card2.addStretch()
        right.addWidget(wrap('差分速度来自相邻关节角和采样时间，不能用于分析高速电流环或判定失步。','note'))
    def request(self):
        if self.owner.worker and self.owner.verify.isEnabled():
            self.owner.compare();self.lastcheck='正在等待静态采样…';self.refresh()
    def refresh(self):
        o=self.owner;live=o.worker is not None
        self.query.setEnabled(live and o.verify.isEnabled() and not o.view.frozen)
        self.report.setText(self.lastcheck)
        data=o.log if live else o.frames
        self.source=('只读采样' if not o.view.frozen else '等待反馈或断开中') if live else ('已断开 · 记录回放' if data is o.log else o.trackSource)
        self.status.setText(self.source+'\n'+(f'最近一帧距今 {max(0,time.monotonic()-o.last):.2f} 秒' if live and o.last else '未接收实时数据'))
        if data:
            t=data[-1][0];span=[10,30,math.inf][self.window.currentIndex()]
            import bisect
            data=data[bisect.bisect_left(data,t-span,key=lambda row:row[0]):]
        self.csv.setEnabled(bool(data));self.snapshot=[]
        if not data:
            self.graph.plot('',[],[]);self.table.clearContents();self.summary.setText('暂无数据');return
        x=[r[0] for r in data];angles=[r[1] for r in data]
        speeds=[None]+[[(b-a)/(x[k]-x[k-1]) for a,b in zip(angles[k-1],angles[k])] for k in range(1,len(x))]
        self.snapshot=[(t,*q,*(v or ['']*6)) for t,q,v in zip(x,angles,speeds)]
        for i,col in enumerate(zip(*angles)):
            put(self.table,i,[AXES[i],*[f'{a:.2f}' for a in [col[-1],min(col),max(col),col[-1]-col[0]]],f'{speeds[-1][i]:.2f}' if speeds[-1] else '—'])
        speed=self.kind.currentIndex();idx=self.axis.currentIndex()
        series=speeds[1:] if speed else angles;xx=x[speed:]
        # Screen decimation does not affect statistics or CSV output.
        stride=max(1,math.ceil(len(xx)/2000))
        pick=list(range(0,len(xx),stride))
        if xx and pick[-1]!=len(xx)-1:pick.append(len(xx)-1)
        self.graph.plot(self.kind.currentText(),[xx[k] for k in pick],[(AXES[i],[series[k][i] for k in pick],COLORS[i]) for i in range(6) if not idx or idx-1==i])
        dt=x[-1]-x[0]
        detail=f'平均 {(len(x)-1)/dt:.2f} 帧/s   ·   最大间隔 {max(b-a for a,b in zip(x,x[1:])):.3f} s' if dt else '至少两帧才可计算速度'
        self.summary.setText(f'{len(x)} 帧   ·   {dt:.2f} s   ·   '+detail+('   ·   曲线已抽样' if stride>1 else ''))
    def export(self):
        savecsv(self,'joint_diagnostics.csv',['time_s',*[a+'_deg' for a in AXES],*[a+'_deg_s' for a in AXES]],self.snapshot)
