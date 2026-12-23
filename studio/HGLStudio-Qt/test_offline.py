import os, time, pathlib
os.environ['QT_QPA_PLATFORM']='offscreen'
import monitor,main
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog
from tempfile import TemporaryDirectory
def until(condition):
 deadline=time.monotonic()+6
 while not condition():
  QTest.qWait(15)
  assert time.monotonic()<deadline
a=main.app();w=main.Studio()
assert w.view.q==main.HOME and w.worker is None
w.grab()
w.set_mode(main.MODE_CONTROL)
for i,(s,b) in enumerate(w.ctrl):
 b.setValue(40+i);assert w.view.q[i]==40+i
 v=w.view.q.copy();values=[n.text() for n in w.values];t=main.tip(v)
 w.shell.click();w.grab()
 assert w.view.q==v and [n.text() for n in w.values]==values and main.np.array_equal(t,main.tip(v))
w.home();w.selftest();print(w.msg.text())
assert '501' in w.msg.text()
w.reference();w.compare();assert '0.0159' in w.msg.text()
assert w.values[4].text()=='79.31'
assert not w.view.mounted and w.mount.isHidden()
w.reference();w.demo();w.start();until(lambda:w.t>.2);w.pause();w.scrub(5000);assert w.t==3
with TemporaryDirectory() as tmp:
 p=pathlib.Path(tmp)/'t.csv'
 QFileDialog.getSaveFileName=lambda *args:(str(p),'')
 w.exportCSV()
 assert main.load_csv(p)==w.frames
for bad in (b'ok 1 2 3 4 5\n',b'ok 1 2 NaN 4 5 6\n',b'error 1 2 3 4 5 6\n',b'ok 1 2 3 4 5 6'):
 try:monitor.parse(bad);raise AssertionError
 except ValueError:pass
calls=[]
class Device:
 in_waiting=0
 fail=False
 def __init__(self,**kw):assert kw['port'] is None and kw['baudrate']==115200
 def __enter__(self):return self
 def __exit__(self,*args):calls.append('closed')
 def open(self):assert self.port=='COM4' and not self.dtr and not self.rts
 def write(self,v):
  calls.append(v)
  values=main.observed if v==b'#GETLPOS\n' else main.historic
  self.buf=('ok '+' '.join(f'{x:.2f}' for x in values)+'\r\n').encode()
  return len(v)
 def read(self,n):
  if self.fail:return b''
  data,self.buf=self.buf[:n],self.buf[n:]
  return data
monitor.identity=lambda:True
monitor.serial.Serial=Device
w.set_mode(main.MODE_READONLY)
w.begin(monitor.Monitor());until(lambda:w.last)
assert not w.ctrl[0][1].isEnabled()
assert w.view.mounted and w.view.q==main.historic
assert 'J2 低于下限 3.31°' in w.hint.text() and 'J3 高于上限 0.12°' in w.hint.text()
assert 'J6' not in w.hint.text()
assert [b.value() for _,b in w.ctrl]==main.historic
assert w.values[4].text()=='79.31' and '未应用装配轴向' in w.poseNote.text()
assert not w.session['checks'][0].mismatch
mounted=w.view.model_frames()
roll=main.np.deg2rad(main.historic[5])
relative=main.np.linalg.inv(mounted[5])@mounted[6]
assert main.np.isclose(relative[2,1],-main.np.sin(roll))
w.mount.click()
assert not w.view.mounted and not main.np.allclose(w.view.model_frames(),mounted)
direct=w.view.model_frames()
assert main.np.isclose((main.np.linalg.inv(direct[5])@direct[6])[2,1],main.np.sin(roll))
assert w.view.q==main.historic and w.values[4].text()=='79.31'
w.mount.click()
w.tabs.setCurrentIndex(3);a.processEvents()
assert w.diag.query.isEnabled() and not w.points.runBtn.isEnabled()
assert w.diag.snapshot and w.diag.snapshot[-1][1:7]==tuple(main.historic)
w.diag.request();until(lambda:'0.0159' in w.msg.text() and '历史帧' not in w.msg.text())
assert '0.0159' in w.diag.lastcheck
Device.fail=True
until(lambda:w.worker is None)
assert not w.diag.query.isEnabled() and not w.points.runBtn.isEnabled()
assert w.view.frozen and not w.ctrl[0][1].isEnabled()
assert w.view.mounted and main.np.array_equal(w.view.model_frames(),mounted)
with TemporaryDirectory() as tmp:
 p=pathlib.Path(tmp)/'raw.csv'
 QFileDialog.getSaveFileName=lambda *args:(str(p),'')
 w.exportCSV()
 assert main.load_csv(p,diagnostic=True)[-1][1]==main.historic
frozen=w.view.q.copy()
w.set_mode(main.MODE_CONTROL)
assert w.points.runBtn.isEnabled() and w.view.q!=frozen
assert not w.view.mounted and w.mount.isHidden() and not w.points.view.mounted
w.set_mode(main.MODE_READONLY)
assert w.view.frozen and w.view.q==frozen and not w.editable()
assert w.view.mounted and main.np.array_equal(w.view.model_frames(),mounted)
assert calls[-1]=='closed' and set(calls[:-1])=={b'#GETJPOS\n',b'#GETLPOS\n'}
print('PASS',calls)
w.close()
