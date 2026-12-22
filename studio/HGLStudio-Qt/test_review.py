"""Offline regressions for the economic controller. Never opens a serial port."""
import csv
import json
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM']='offscreen'
import main
import monitor
from economic import LIMITS, INIT, violations
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

app=main.app()
w=main.Studio()
w.resize(1060,700)
w.show()
app.processEvents()
p=w.points
d=w.diag
uid=monitor.PREFIX+'MOCK'
j1=[-.59,*INIT[1:]]
J=b'#GETJPOS\n'
L=b'#GETLPOS\n'
calls=[]

def until(condition):
    end=time.monotonic()+7
    while not condition():
        QTest.qWait(12)
        assert time.monotonic()<end,(w.msg.text(),w.diag.lastcheck)

class Device:
    delay=.54
    mode='normal'
    def __init__(self,**kw):
        assert kw['port'] is None and kw['baudrate']==115200 and kw['write_timeout']==.5
        self.buf=b''
        self.after_l=False
        self.in_waiting=0
    def __enter__(self):return self
    def __exit__(self,*_):pass
    def open(self):
        assert not self.dtr and not self.rts and self.port=='COM4'
        if self.mode=='busy':raise monitor.serial.SerialException('busy')
    def write(self,cmd):
        assert cmd in (J,L)
        calls.append(cmd)
        if self.mode=='disconnect':raise OSError('device lost')
        q=j1.copy()
        if self.after_l and self.mode=='moving':q[1]+=.03
        self.after_l=cmd==L
        v=main.fk(q,main.candidate) if cmd==L else q
        self.buf=('ok '+' '.join(f'{x:.2f}' for x in v)+'\r\n').encode()
        if self.mode=='bad':self.buf=b'error\n'
        self.ready=time.monotonic()+self.delay
        return len(cmd)
    def read(self,n):
        if time.monotonic()<self.ready:
            time.sleep(.005)
            return b''
        data,self.buf=self.buf[:n],self.buf[n:]
        if not self.buf and self.mode=='extra':self.in_waiting=1
        return data

def run(tmp):
    w.set_mode(main.MODE_CONTROL)
    for ports,expected in [([],None),([('COM4',uid)],uid),([('COM4',uid)]*2,None),
                           ([('COM4',uid.replace('MI_00','MI_01'))],None),([('COM7',uid)],None)]:
        with patch.object(monitor,'present_ports',return_value=ports):
            assert monitor.identity()==expected
    assert '奇异' in w.hint.text()
    for i,limits in enumerate(LIMITS):
        for spin in [p.spins[i],w.ctrl[i][1]]:
            assert (spin.minimum(),spin.maximum())==limits
    invalid=[0,150,0,0,0,0]
    assert len(violations(invalid))==2
    try:p.apply([[2,*invalid]]+[None]*7)
    except ValueError as exc:assert 'J2' in str(exc) and 'J3' in str(exc)
    else:raise AssertionError('out of bounds JSON')
    p.data[0]=[2,*invalid]
    p.preview()
    assert '越界' in p.notice.text() and w.view.q==main.HOME
    p.remove()
    original=w.frames.copy()
    path=tmp/'data.csv'
    QFileDialog.getSaveFileName=QFileDialog.getOpenFileName=lambda *a:(str(path),'')
    path.write_text('0,0,150,0,0,0,0\n')
    w.importCSV()
    assert '越界' in w.msg.text() and w.frames==original
    w.import_record()
    assert d.snapshot[0][2]==150 and 'J3' in d.summary.text()
    w.compare()
    p.capture()
    assert not w.editable() and 'J2' in w.hint.text() and 'J3' in w.hint.text()
    w.home()
    p.capture();p.store();p.save()
    saved=json.loads(path.read_text('utf8'))
    assert saved['format']=='HGL-points-2' and saved['data']['metadata'][0]['verified'] is False
    p.remove();p.load()
    assert p.data[0]==[2,*main.HOME] and p.meta[0]['source']=='文件导入'
    p.apply(saved['data']['rows'])
    assert p.meta[0]['verified'] is False
    w.set_mode(main.MODE_READONLY)
    with patch.object(monitor,'identity',side_effect=[uid,uid+'2']):
        w.begin(monitor.Monitor());until(lambda:w.worker is None)
        assert '实例已变化' in w.msg.text() and not calls
    monitor.identity=lambda:uid
    w.begin(monitor.Monitor())
    until(lambda:w.last)
    assert w.view.q==j1 and not w.editable() and not w.points.copyBtn.isEnabled()
    assert [l.text() for l,_ in w.states]==['未知','临界','临界']+['同初值']*3
    p.capture();w.add()
    assert p.view.q==main.HOME and w.frames==original
    w.tabs.setCurrentIndex(3)
    d.request()
    until(lambda:len(w.session['checks'])==2)
    session=w.session
    trace=session['checks'][1].row()
    assert trace[0]<trace[7]<trace[14] and trace[14]-trace[0]>1.47
    assert 'mm' in trace[-1] and calls[:3]==[J,L,J] and calls[-3:]==[J,L,J]
    print('540ms replies, J-L-J elapsed from first TX >=',round(trace[14]-trace[0]+.54,2),'s')
    Device.mode='moving';Device.delay=.01
    d.request()
    until(lambda:len(session['checks'])==3)
    assert '跳过' in session['checks'][2].result
    w.stop();until(lambda:w.worker is None)
    assert w.frames==original and w.view.frozen and not w.editable()
    w.add();p.capture()
    assert w.frames==original and p.view.q==main.HOME
    d.export_checks()
    rows=list(csv.reader(path.read_text('utf-8-sig').splitlines()))
    assert len(rows)==4 and all(len(row)==29 for row in rows)
    assert '逐轴状态未知' in rows[1][-3] and 'ok ' in rows[1][-4]
    d.export_raw()
    assert main.load_csv(path)==session['data']
    w.set_mode(main.MODE_CONTROL)
    w.importCSV()
    assert not w.editable() and w.view.q==j1
    w.demo()
    w.set_mode(main.MODE_READONLY)
    for mode,why in [('busy','打开失败'),('disconnect','设备断开'),('extra','多余数据'),('bad','格式不符'),('timeout','读超时')]:
        Device.mode=mode
        Device.delay=1 if mode=='timeout' else 0
        w.begin(monitor.Monitor());until(lambda:w.worker is None)
        assert why in w.msg.text(),w.msg.text()
        assert not w.log and w.frames==original and session['data']
    d.records.setCurrentIndex(w.sessions.index(session)+1)
    assert len(d.snapshot)==len(session['data'])
    Device.mode='normal';Device.delay=.03
    w.begin(monitor.Monitor());until(lambda:w.last)
    w.last-=2
    w.timeout()
    assert w.view.frozen and not w.worker.stop.is_set() and not w.verify.isEnabled()
    until(lambda:not w.view.frozen)
    assert w.verify.isEnabled() and w.watch.isActive()
    w.worker.deadline=time.monotonic()-1
    w.timeout();until(lambda:w.worker is None)
    assert '超时' in w.msg.text() and w.frames==original and not w.watch.isActive()
    assert set(calls)=={J,L}

monitor.serial.Serial=Device
try:
    with TemporaryDirectory() as tmp:run(Path(tmp))
finally:
    w.close()
print('PASS identity, stale data, timing, dropped axes, limits, CSV, point metadata, audit, disconnect and reconnect')
