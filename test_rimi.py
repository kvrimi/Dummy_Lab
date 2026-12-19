"""Qt 2.3 offline tests. No USB enumeration, connection or firmware access."""
import os
import time
import tempfile
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'

import main
import monitor
import viewport
from PySide6.QtCore import Qt, QPoint, QEvent
from PySide6.QtTest import QTest
from workspace_pages import envelope_indices

def forbidden(*args, **kwargs):
    raise AssertionError('unexpected device access')

monitor.serial.Serial=monitor.identity=forbidden
a=main.app()
w=main.Studio()
w.resize(1060,700)
w.show()
a.processEvents()

def tick_until_idle():
    for _ in range(85):
        if not w.light.timer.isActive():return
        w.light.advance()
    raise AssertionError('light did not settle')

def check_hover():
    assert w.windowTitle().startswith('rimi') and len(w.windowIcon().availableSizes())>=6
    assert w.minimumSizeHint().width()<=1060 and w.minimumSizeHint().height()<=700
    view=w.view
    state=(tuple(view.q),view.az,view.el,view.zoom,view.pan)
    w.light.reset()
    original=view.grab().toImage()
    with patch.object(viewport,'native',wraps=viewport.native) as raster:
        QTest.mouseMove(view,QPoint(60,182))
        tick_until_idle()
        first=view.grab().toImage()
        assert w.light.power==1 and first!=original
        QTest.mouseMove(view,QPoint(411,204))
        first_x=w.light.point.x()
        w.light.advance()
        assert first_x<w.light.point.x()<w.light.target.x()
        tick_until_idle()
        assert view.grab().toImage()!=first and not raster.called
        assert state==(tuple(view.q),view.az,view.el,view.zoom,view.pan)
        QTest.mouseMove(w.ctrl[1][0],QPoint(20,10))
        assert w.light.target.x()>.6
        a.sendEvent(w,QEvent(QEvent.Leave))
        tick_until_idle()
        assert view.grab().toImage()==original and not raster.called
        w.glow.click()
        QTest.mouseMove(view,QPoint(86,176))
        assert not w.light.timer.isActive() and view.grab().toImage()==original
        w.glow.click()
        QTest.mousePress(view,Qt.LeftButton,pos=QPoint(80,80))
        QTest.mouseMove(view,QPoint(126,102))
        QTest.mouseRelease(view,Qt.LeftButton,pos=QPoint(126,102))
        view.grab()
        assert view.az!=state[1] and raster.called
        raster.reset_mock()
        view.zoom=1.23;view.grab()
        assert raster.called
        raster.reset_mock()
        w.shell.click();view.grab()
        assert raster.called
        w.shell.click();view.reset()
        w.reference();view.grab()
        assert len(view._layers)==2
        w.reference();view.grab()
        assert len(view._layers)==1
        raster.reset_mock()
        w.edit(0,42);view.grab()
        assert raster.called and view.q[0]==42
    w.demo()
    w.start()
    QTest.mouseMove(view,QPoint(93,183))
    QTest.qWait(240)
    w.pause()
    assert w.t>0 and w.view.q!=main.HOME
    for page in (1,2,3,0):
        w.tabs.setCurrentIndex(page)
        w.light.follow(.62,.21)
        w.light.advance()
        assert not w.grab().isNull()
    w.hide()
    assert not w.light.timer.isActive()

def check_files():
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'axes.csv'
        f.write_text('time_s,J2_deg,J1_deg,J3_deg,J4_deg,J5_deg,J6_deg\n0,10,40,90,0,0,0\n')
        assert main.load_csv(f)[0][1]==[40,10,90,0,0,0]
        for bad in ('time_s,J1,J1,J3,J4,J5,J6\n0,0,0,90,0,0,0',
                    'time_s,X,Y,Z,RX,RY,RZ\n0,0,0,90,0,0,0',
                    '0,0,0,90,0,0,0\n1e-319,1,1,90,0,0,0',
                    '0,0,0,90,0,0,0\n1970-01-01T00:00:02+00:00,0,0,90,0,0,0'):
            f.write_text(bad)
            try:main.load_csv(f)
            except ValueError:pass
            else:raise AssertionError(bad)

def check_peaks():
    w.frames=[(i*.1, [0,0,90,0,0,100 if i==13 else 0]) for i in range(4000)]
    d=w.diag
    d.records.setCurrentIndex(0)
    d.refresh()
    assert max(d.graph.series[-1][1])==100
    d.kind.setCurrentIndex(1)
    speed=d.graph.series[-1][1]
    assert max(speed)>999 and min(speed)<-999
    assert len(d.snapshot)==4000
    arr=main.np.random.default_rng(2).normal(size=(50000,6)).tolist()
    indices=envelope_indices(arr,range(6))
    assert indices[0]==0 and indices[-1]==49999 and len(indices)<=2000
    for k,col in enumerate(zip(*arr)):
        keep=[arr[i][k] for i in indices]
        assert max(col)==max(keep) and min(col)==min(keep)

def check_monitor():
    # A pending J response cannot be reused as the first sample of a new check.
    sent=[]
    class Device:
        def __init__(self,**kw):pass
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def open(self):pass

    worker=monitor.Monitor()
    def read(dev,phase,pose=False):
        sent.append(pose)
        if len(sent)==1:worker.check.set()
        if len(sent)>=4:worker.stop.set()
        return time.monotonic(),main.HOME
    with patch.object(monitor,'identity',return_value='MOCK'), patch.object(monitor.serial,'Serial',Device):
        worker.request=read
        worker.run()
    assert sent==[False,False,True,False]
    w.demo();w.start()
    with patch.object(monitor,'identity',return_value=None):
        w.begin(monitor.Monitor())
        assert w.worker.wait(2000)
    assert not w.playTimer.isActive()
    prev=w.frames
    w.clear();w.scrub(5000);w.demo();w.start();w.tick()
    assert w.frames is prev and w.view.frozen and not w.playTimer.isActive()
    a.processEvents()
    assert w.worker is None and w.frames is prev

try:
    check_hover()
    check_files()
    check_peaks()
    check_monitor()
finally:
    w.close()
print('PASS rimi brand, mouse, cache, playback, CSV order, peaks, monitor isolation')
