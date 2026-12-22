"""Run without any connected hardware."""
import os, math, tempfile, json, copy
os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
import main,monitor
from control_lab import Controller,DEFAULT,simulate
from PySide6.QtWidgets import QFileDialog,QMessageBox
from PySide6.QtTest import QTest
def reject(fn,data):
    try:fn(data)
    except ValueError:return
    raise AssertionError('invalid profile accepted')
def block(*a,**k):raise AssertionError('unexpected port access')
monitor.serial.Serial=block
c=Controller(DEFAULT)
# DCE signed shifts, integral carry and saturation
assert c.tick(256,128)[0]==(200*256+600+250)>>10
assert c.frac==80
c=Controller(DEFAULT)
assert c.tick(-1,-1)==(-1,False) and c.frac==4 and c.integral==-3
for _ in range(250):out,sat=c.tick(5000,1000000)
assert out==1000 and sat and c.integral==1024000
v=Controller(dict(DEFAULT,vd=2),True)
assert v.tick(0,1024)==(7,False) and v.tick(0,1024)==(5,False)
for mode in (True,False):
    for d in [0,-3000,1600]:
        data,stats=simulate(dict(DEFAULT,distance=d,current=125),mode)
        assert all(abs(r[4])<=125 and all(math.isfinite(x) for x in r) for r in data)
        assert len(data)==1601 and data[-1][0]==.8
a=main.app();w=main.Studio();w.show();a.processEvents()
w.set_mode(main.MODE_CONTROL)
w.tabs.setCurrentIndex(2);a.processEvents();l=w.lab
assert l.fields['kv'].isVisible() and not l.fields['vp'].isVisible()
l.capture();before=l.rows.copy();l.fields['kp'].setValue(100);l.refresh()
assert before!=l.rows and len(l.graph.series)==3 and l.refs[0]['kp']==200
l.axis.setCurrentIndex(1);assert l.fields['kp'].value()==200
l.mode.setCurrentIndex(1);assert not l.fields['kv'].isVisible() and l.fields['vp'].isVisible()
l.fields['vd'].setValue(1);l.refresh();assert l.profiles[1]['vd']==1
bad=copy.deepcopy(l.profiles);bad[5]['kp']=-1;reject(l.apply,bad)
assert l.profiles[0]['kp']==100
p=w.points;w.tabs.setCurrentIndex(1);p.capture();p.store()
p.table.setCurrentCell(3,0);p.spins[2].setValue(123);p.seconds.setValue(3.3);p.store()
assert p.trajectory()==[(0,main.HOME),(3.3,[0,0,123,0,0,0])]
p.move(-1);assert p.index()==2 and p.data[3] is None
reject(p.apply,[[1]*6]*8);reject(p.apply,[[float('nan')]*7]*8)
QMessageBox.question=lambda *args:QMessageBox.Yes
p.run();assert w.playTimer.isActive() and w.tabs.currentIndex()==0
w.scrub(5000);assert abs(w.view.q[2]-106.5)<1e-8
w.tabs.setCurrentIndex(3);d=w.diag;d.kind.setCurrentIndex(1)
assert abs(d.snapshot[-1][9]-10)<1e-6 and not d.query.isEnabled()
with tempfile.TemporaryDirectory() as tmp:
    file=str(Path(tmp)/'tmp.json')
    QFileDialog.getOpenFileName=QFileDialog.getSaveFileName=lambda *a:(file,'')
    l.save();l.reset();l.load();assert l.profiles[1]['vd']==1
    d.export();assert len(Path(file).read_text(encoding='utf-8-sig').splitlines())==3
w.clear();d.refresh();assert not d.snapshot
w.close()
print('PASS controller, limits, plots, profiles, points, interpolation, diagnostics, export and offline isolation')
