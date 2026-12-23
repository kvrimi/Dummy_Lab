"""Local pose library and read-only diagnostics."""
import math,time
import numpy as np
from telemetry import Frames,Window,matrix,raw_rows
from datetime import datetime
from economic import LIMITS,require_pose,warning,violations,CACHE_NOTICE,axis_state
from PySide6.QtCore import Qt,QSignalBlocker
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QDoubleSpinBox,QMessageBox,QDialog,QPlainTextEdit
from PySide6.QtGui import QFont
from panels import (lbl,btn,combo,card,wrap,line,table,put,View,Graph,AXES,COLORS,
                    save_json,read_json,savecsv)
from controller_pose import controller_fk

class Points(QWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.data=[None]*8;self.meta=[None]*8
        layout=QHBoxLayout(self);layout.setContentsMargins(16,0,16,16);layout.setSpacing(14)
        c=QVBoxLayout();layout.addLayout(c,4);panel=card(c,1,tint=True)
        self.copyBtn=btn('复制当前姿态',self.capture);self.title=lbl('点位 A','heading');panel.addLayout(line(self.title,None,self.copyBtn))
        self.view=View();self.view.setMinimumSize(290,220);panel.addWidget(self.view,1)
        self.xyz=wrap('','result');panel.addWidget(self.xyz)
        self.spins=[]
        for offset in (0,3):
            row=line()
            for i in range(offset,offset+3):
                s=QDoubleSpinBox();s.setRange(*LIMITS[i]);s.setDecimals(2);s.setKeyboardTracking(False)
                s.setButtonSymbols(QDoubleSpinBox.NoButtons);s.setMinimumWidth(63);s.valueChanged.connect(self.draw)
                row.addWidget(lbl(AXES[i]));row.addWidget(s,1);self.spins.append(s)
            panel.addLayout(row)
        self.seconds=QDoubleSpinBox();self.seconds.setRange(.1,600);self.seconds.setValue(2);self.seconds.setSuffix(' s')
        panel.addLayout(line(lbl('插值时长'),self.seconds,None,btn('保存到选中行',self.store,True)))
        c=QVBoxLayout();layout.addLayout(c,6);panel=card(c,1)
        panel.addLayout(line(lbl('点位库   /   A – H','heading'),None,btn('载入点位',self.load),btn('保存点位',self.save)))
        self.table=table(['点','秒',*AXES],8);self.table.verticalHeader().setDefaultSectionSize(39);panel.addWidget(self.table,1)
        self.openBtn=btn('预览选中点',self.preview)
        self.simRunBtn=btn('模拟执行点位',self.run_sim)
        self.runBtn=btn('生成并回放',self.run,True)
        panel.addLayout(line(btn('上移',lambda:self.move(-1)),btn('下移',lambda:self.move(1)),btn('清除',self.remove),None,self.openBtn,self.simRunBtn,self.runBtn))
        self.notice=wrap('复制姿态后可修改各轴，再保存到选中行。','result');panel.addWidget(self.notice)
        c.addWidget(wrap('按 A–H 顺序跳过空行，首点从 0 秒开始。仅作关节角线性插值，不模拟固件调速、到位时间或制动距离。不会发送点位。','note'))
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
        self.origin='本地编辑'
        if item:
            self.origin=self.meta[i]['source']
            self.notice.setText(self.origin+'   /   '+self.meta[i]['at']+'   /   仅仿真，未经实机验证')
        else:self.notice.setText('可编辑本地草稿。只读监视、历史帧和 CSV 不可直接采点。')
    def set_angles(self,q):
        require_pose(q)
        for n,v in zip(self.spins,q):
            with QSignalBlocker(n):n.setValue(v)
        self.draw()
    def draw(self):
        q=[n.value() for n in self.spins];self.view.q=q;self.view.update()
        p=[v if abs(v)>=.005 else 0 for v in controller_fk(q)]
        self.xyz.setText('   '.join(f'{k} {x:.2f}' for k,x in zip(['X','Y','Z'],p))+' mm\n'+'   '.join(f'{k} {x:.2f}°' for k,x in zip(['RX','RY','RZ'],p[3:]))+'\n'+warning(q,p))
    def capture(self):
        if not self.owner.editable():
            self.notice.setText('仅允许复制离线仿真。无法确认各轴在线及数据时效。');return
        self.set_angles(self.owner.view.q);self.origin='离线复制'
        self.notice.setText('已复制至草稿，保存后生效。')
    def store(self):
        if not self.owner.can_control():return
        try:require_pose(self.view.q)
        except ValueError as exc:self.notice.setText(str(exc));return
        i=self.index();self.data[i]=[self.seconds.value(),*self.view.q]
        self.meta[i]={'source':self.origin,'at':datetime.now().astimezone().isoformat(timespec='seconds'),'verified':False}
        self.update_table(i)
        self.notice.setText('已记录离线点位 '+chr(65+i)+'。关闭程序前请保存点位文件。')
    def save(self):
        save_json(self,'points',{'rows':self.data,'metadata':self.meta})
    def move(self,delta):
        if not self.owner.can_control():return
        i=self.index();j=i+delta
        if 0<=j<len(self.data):
            self.meta[i],self.meta[j]=self.meta[j],self.meta[i];self.data[i],self.data[j]=self.data[j],self.data[i];self.update_table(j)
    def remove(self):
        if not self.owner.can_control():return
        i=self.index();self.data[i]=self.meta[i]=None;self.update_table(i)
    def preview(self):
        item=self.data[self.index()]
        if not self.owner.can_control():return
        if self.owner.sim.estop:self.notice.setText('急停锁存中，请先在三维姿态页解除急停。');return
        if item is None:self.notice.setText('请先保存该点。');return
        try:require_pose(item[1:])
        except ValueError as exc:self.notice.setText(str(exc));return
        self.owner.pause();self.owner.stop_sim_anim();self.owner.display(item[1:],"点位");self.owner.tabs.setCurrentIndex(0)
    def trajectory(self):
        t=0;frames=[]
        for item in self.data:
            if item:
                require_pose(item[1:])
                if frames:t+=item[0]
                frames.append((t,item[1:]))
        return frames
    def run(self):
        if not self.owner.can_control():return
        if self.owner.sim.estop:self.notice.setText('急停锁存中，请先在三维姿态页解除急停。');return
        try:frames=self.trajectory()
        except ValueError as exc:self.notice.setText(str(exc));return
        if len(frames)<2:self.notice.setText('至少保存两个点位后才能回放。');return
        if self.owner.frames and QMessageBox.question(self,'替换离线轨迹','这会替换当前离线轨迹。只读记录会保留。继续吗？',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        self.owner.pause();self.owner.trackSource='离线点位 · 插值回放';self.owner.frames=frames;self.owner.tabs.setCurrentIndex(0);self.owner.showtime(0);self.owner.start()
    def run_sim(self):
        if not self.owner.can_control():return
        try:frames=self.trajectory()
        except ValueError as exc:self.notice.setText(str(exc));return
        if not frames:self.notice.setText('至少保存一个点位后再模拟执行。');return
        self.owner.execute_points_sim(frames)
    def load(self):
        if not self.owner.can_control():return
        data=read_json(self,'points')
        if data is None:return
        try:self.apply(data)
        except (ValueError,OverflowError,TypeError) as exc:self.notice.setText(str(exc) if '越界' in str(exc) else '点位文件格式无效。')
    def apply(self,data):
        if not self.owner.can_control():return
        meta=None
        if isinstance(data,dict):
            meta=data.get('metadata');data=data.get('rows')
            if not isinstance(meta,list) or len(meta)!=8:raise ValueError()
        if not isinstance(data,list) or len(data)!=8:raise ValueError()
        clean=[None]*8
        for i,r in enumerate(data):
            if r is None:
                if meta is not None and meta[i] is not None:raise ValueError()
                continue
            if not isinstance(r,list) or len(r)!=7 or not all(type(n) in (int,float) and math.isfinite(n) for n in r):raise ValueError()
            if not .1<=r[0]<=600:raise ValueError()
            require_pose(r[1:],'点位 '+chr(65+i)+' ')
            stamp='时间未知'
            if meta is not None:
                if not isinstance(meta[i],dict) or meta[i].get('verified') is not False:raise ValueError()
                stamp=meta[i].get('at')
                if not isinstance(stamp,str):raise ValueError()
                if stamp!='时间未知':stamp=datetime.fromisoformat(stamp).isoformat(timespec='seconds')
            clean[i]={'source':'文件导入','at':stamp,'verified':False}
        self.meta=clean;self.data=data;self.update_table(0);self.notice.setText('已载入本地点位。')

def envelope_indices(rows, columns, budget=2000):
    """Sample in time order and keep each visible axis' extrema per bucket."""
    n=len(rows)
    if n<=budget:return range(n)
    buckets=max(1,(budget-2)//(2*len(columns)))
    width=math.ceil(n/buckets)
    values=np.asarray(rows)
    groups,tail=divmod(n,width)
    offsets=np.arange(groups)*width
    keep=[np.array([0,n-1])]
    for col in columns:
        y=values[:,col]
        block=y[:groups*width].reshape(groups,width)
        keep.extend((offsets+block.argmin(axis=1),offsets+block.argmax(axis=1)))
        if tail:
            last=y[-tail:]
            keep.append(n-tail+np.array([last.argmin(),last.argmax()]))
    return np.unique(np.concatenate(keep)).tolist()


class Diagnostics(QWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.snapshot=[];self.lastcheck='尚未核对';self.source='离线轨迹'
        outer=QHBoxLayout(self);outer.setContentsMargins(16,0,16,16);outer.setSpacing(14)
        left=QVBoxLayout();outer.addLayout(left,7);panel=card(left,1)
        self.heading=lbl('关节曲线','heading');self.axis=combo(['全部关节',*AXES]);self.kind=combo(['角度 / °','差分速度 / °/s'])
        self.window=combo(['近 10 秒','近 30 秒','全部时间']);self.window.setCurrentIndex(2)
        self.csv=btn('导出数据',self.export)
        panel.addLayout(line(self.heading,None,self.axis,self.kind,self.window,self.csv))
        self.records=combo(['当前离线轨迹']);self.records.setMaximumWidth(248);self.records.currentIndexChanged.connect(self.refresh)
        self.importBtn=btn('导入记录',owner.import_record)
        self.trace=btn('导出核对记录',self.export_checks)
        self.raw=btn('导出完整采样',self.export_raw)
        self.removeBtn=btn('移除记录',self.remove_session)
        self.session_number=0
        panel.addLayout(line(self.records,None,self.importBtn,self.raw,self.trace,self.removeBtn))
        self.graph=Graph();panel.addWidget(self.graph,1)
        self.summary=wrap('','result');panel.addWidget(self.summary)
        self.table=table(['关节','最后角度 °','最小 °','最大 °','变化量 °','最后速度 °/s'],6)
        self.table.setMaximumHeight(228);self.table.setMinimumHeight(181);self.table.verticalHeader().setMinimumSectionSize(20);self.table.verticalHeader().setSectionResizeMode(self.table.verticalHeader().ResizeMode.Stretch)
        panel.addWidget(self.table)
        for box in [self.axis,self.kind,self.window]:box.currentIndexChanged.connect(self.refresh)
        right=QVBoxLayout();outer.addLayout(right,3)
        card1=card(right,tint=True);card1.addWidget(lbl('数据来源','heading'));self.status=wrap('','result');card1.addWidget(self.status)
        self.query=btn('核对缓存',self.request,True)
        self.inspect=btn('核对详情',self.details)
        card1.addLayout(line(self.query,self.inspect))
        self.report=wrap('尚未核对');card1.addWidget(self.report)
        card2=card(right,1);card2.addWidget(lbl('接口核查','heading'))
        for title,body in [
            ('只读反馈','COM4  ·  115200  ·  8N1\n#GETJPOS  关节缓存\n#GETLPOS  同一缓存的正解'),
            ('位置 DCE','USB ASCII 有 Kp、Ki、Kd，Native 另有 Kv。当前查询无增益读回，程序不写参数。'),
            ('未验证项目','逐轴反馈年龄、在线、使能、电流与固件版本未知。断开监视不会停机。')]:
            card2.addWidget(lbl(title,'result'));card2.addWidget(wrap(body))
        card2.addStretch()
        right.addWidget(wrap('差分速度来自相邻关节角和采样时间，不能用于分析高速电流环或判定失步。','note'))
    def request(self):
        if self.owner.worker and self.owner.verify.isEnabled():
            self.owner.compare();self.refresh()
    def add_session(self,session):
        title=session['name'][:19].replace('T',' ') if session['reason']=='监视中' else session['name'][:19]
        self.session_number+=1
        self.records.addItem('记录 '+str(self.session_number)+'   '+title)
        self.records.setItemData(self.records.count()-1,session['name'],Qt.ToolTipRole)
        self.records.setCurrentIndex(self.records.count()-1)
    def selected(self):
        i=self.records.currentIndex()
        return self.owner.sessions[i-1] if i>0 else None
    def remove_session(self):
        o=self.owner
        session=self.selected()
        if not session or o.worker and session is o.session:return
        if QMessageBox.question(self,'移除记录','从本次运行中移除所选记录和核对结果？未导出的数据将丢失，原文件不受影响。',
                                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        if self.selected() is not session:return
        i=self.records.currentIndex()
        with QSignalBlocker(self.records):
            o.sessions.pop(i-1)
            self.records.removeItem(i)
            self.records.setCurrentIndex(0)
        if session is getattr(o,'session',None):
            o.session=None
            o.log=Frames()
            o.progress()
            if o.source!='历史帧':o.detailBtn.setEnabled(False)
        self.refresh()

    def details(self,session=None):
        session=session or self.selected()
        if not session:return
        group=session['checks'][-1] if session['checks'] else None
        self.show_detail(group,session)
    def show_detail(self,group,session=None):
        dialog=QDialog(self.owner)
        dialog.setWindowTitle('核对详情   /   最近一组与接收记录')
        dialog.resize(730,490)
        layout=QVBoxLayout(dialog)
        lines=[group.detail() if group else '没有完整的三帧核对结果。']
        if group and group.packets:
            lines.extend(['','三帧原文'])
            lines.extend(f'{name}  {raw!r}' for _,name,raw in group.packets)
        if session and session.get('packets'):
            lines.extend(['',session['reason'],'结束前的接收记录（每段最多 128 字节）'])
            lines.extend(f'{t-session["epoch"]:.3f} s  {name}  {raw!r}' for t,name,raw in session['packets'])
        text=QPlainTextEdit();text.setReadOnly(True);text.setFont(QFont('Consolas',10))
        text.setPlainText('\n'.join(lines));layout.addWidget(text)
        layout.addLayout(line(None,btn('关闭',dialog.accept,True)))
        dialog.exec()

    def export_checks(self):
        session=self.selected()
        if not session:return
        header=['session','instance','J0_s',*['start_'+a for a in AXES],'L_s','X','Y','Z','RX','RY','RZ','J1_s',*['end_'+a for a in AXES],'raw_J0','raw_L','raw_J1','result','recent_rx','reason']
        recent=' | '.join(f'{t-session["epoch"]:.6f} s {name} {raw!r}' for t,name,raw in session.get('packets',()))
        reason=session['reason']
        count=len(session['checks'])
        def rows():
            for i in range(count):
                yield [session['name'],session['instance'],*session['checks'][i].row(),recent if i==count-1 else '',reason]
            if not count:
                yield [session['name'],session['instance'],*(['']*24),'核对未完成 · '+CACHE_NOTICE,recent,reason]
        savecsv(self,'J-L-J.csv',header,rows())
    def export_raw(self,session=None):
        session=session or self.selected()
        if session:self.save_samples('COM4_raw.csv',['time_s',*[a+'_deg' for a in AXES]],raw_rows(session['data']),session)
    def save_samples(self,name,header,rows,session):
        if session and 'epoch' in session:
            savecsv(self,name,header+['cache_status'],((*row,CACHE_NOTICE) for row in rows))
        else:savecsv(self,name,header,rows)
    def progress(self):
        o=self.owner;session=self.selected()
        live=bool(o.worker and session is o.session)
        self.query.setEnabled(live and o.verify.isEnabled() and not o.view.frozen and not o.worker.stop.is_set())
        self.removeBtn.setEnabled(bool(session and not live))
        self.trace.setEnabled(bool(session and (session['checks'] or session.get('packets'))))
        self.inspect.setEnabled(self.trace.isEnabled())
        self.raw.setEnabled(bool(session and session['data']))
        self.report.setText(self.lastcheck if live else session.get('summary','尚未核对') if session else '选取只读记录可查看核对结果')
        self.source=o.trackSource if not session else session['reason']
        detail='仿真数据' if not session else '各轴在线与使能未知'
        if not session and not o.can_control():
            self.source='只读模式'
            detail='连接后查看采样，或选择已有记录。'
        if live:
            now=time.monotonic()
            def age(t):return f'{max(0,now-t):.2f} s' if t else '等待'
            detail=f'{o.worker.phase} · USB 回复距今 {age(o.worker.last_reply)}\n关节帧距今 {age(o.last)} · 逐轴状态未知'
        self.status.setText(self.source+'\n'+detail)
        self.status.setToolTip(str(session['instance']) if session else '')
    def refresh(self):
        self.progress()
        session=self.selected()
        data=session['data'] if session else (self.owner.frames if self.owner.can_control() else [])
        self.csv.setEnabled(bool(data))
        if not data:
            self.snapshot=[]
            self.graph.plot('',[],[]);self.table.clearContents();self.summary.setText('暂无数据');return
        values=matrix(data)
        span=(10,30,math.inf)[self.window.currentIndex()]
        start=int(np.searchsorted(values[:,0],values[-1,0]-span))
        self.snapshot=Window(data,start)
        x=values[start:,0]
        angles=values[start:,1:]
        gaps=np.diff(x)
        speed=self.kind.currentIndex()
        idx=self.axis.currentIndex()
        columns=[idx-1] if idx else list(range(6))
        latest=(angles[-1]-angles[-2])/gaps[-1] if len(gaps) else None
        exceeded=[]
        lows,highs=angles.min(axis=0),angles.max(axis=0)
        for i,(lo,hi) in enumerate(LIMITS):
            if lows[i]<lo or highs[i]>hi:exceeded.append(AXES[i])
            stats=(angles[-1,i],lows[i],highs[i],angles[-1,i]-angles[0,i])
            put(self.table,i,[AXES[i],*[f'{a:.2f}' for a in stats],f'{latest[i]:.2f}' if latest is not None else '—'])
        series=angles
        if speed:
            series=np.diff(angles,axis=0)
            series/=gaps[:,None]
        # Only the <=2000 display points survive a refresh. Do not retain
        # views that pin the backing array while a serial reply is appended.
        pick=envelope_indices(series,columns)
        xx=x[speed:][pick].tolist()
        self.graph.plot(self.kind.currentText(),xx,[(AXES[i],series[pick,i].tolist(),COLORS[i]) for i in columns])
        dt=x[-1]-x[0]
        detail=f'平均 {(len(x)-1)/dt:.2f} 帧/s   ·   最大间隔 {gaps.max():.3f} s' if dt else '至少两帧才可计算速度'
        if exceeded:detail+='   窗内越界 '+'、'.join(exceeded)
        alerts=violations(angles[-1]);detail+=('   末帧越界  '+'  '.join(alerts)) if alerts else ''
        near=[AXES[i] for i,x in enumerate(angles[-1]) if axis_state(i,x)=='临界']
        if session and near:detail+='   末帧临界（舍入约 ±0.005°）'+'、'.join(near)
        self.summary.setText(f'{len(x)} 帧   ·   {dt:.2f} s   ·   '+detail+('   ·   曲线已抽样' if len(pick)<len(series) else ''))
    def export(self):
        self.refresh()  # Include samples received between throttled graph updates.
        self.save_samples('joint_diagnostics.csv',['time_s',*[a+'_deg' for a in AXES],*[a+'_deg_s' for a in AXES]],self.snapshot,self.selected())
