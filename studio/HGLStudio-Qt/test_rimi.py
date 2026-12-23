"""Qt 2.4 offline tests. No USB enumeration, connection or firmware access."""
import os
import time
import tempfile
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'

import main
import monitor
import viewport
from economic import INIT
from PySide6.QtCore import Qt, QPoint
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

def check_mount_axes():
    np=main.np
    # Check relative rotations in each link's own frame, including J6 roll
    # which cannot be detected by comparing only the position of the tool.
    initial=viewport.chain(INIT)
    np.testing.assert_array_equal(viewport.chain(INIT,mounted=True),initial)
    for base in (INIT,[25,-67,169,18,-12,350]):
        before=viewport.chain(base,mounted=True)
        for i,(axis,sign) in enumerate([(2,1),(1,-1),(1,-1),(0,1),(1,-1),(0,-1)]):
            for travel in (-7,7):
                q=list(base)
                q[i]+=travel
                after=viewport.chain(q,mounted=True)
                np.testing.assert_array_equal(after[:i+1],before[:i+1])
                delta=np.linalg.inv(before[i+1])@after[i+1]
                expected=viewport.transform(axis,sign*travel,(0,0,0))
                np.testing.assert_allclose(delta,expected,atol=1e-10)
                # Every downstream link inherits exactly that rigid rotation.
                motion=after[i+1]@np.linalg.inv(before[i+1])
                np.testing.assert_allclose(after[i+1:],motion@before[i+1:],atol=1e-10)

    q=[12,-80,184,9,-16,31]
    w.display(q,'主控缓存')
    a.processEvents()
    assert w.mount.isVisible() and w.mount.isChecked()
    assert w.minimumSizeHint().width()<=1060 and w.minimumSizeHint().height()<=700
    expected=viewport.chain([12,-70,176,9,16,-31])
    np.testing.assert_allclose(w.view.model_frames(),expected)
    assert viewport.MOUNT_REVERSED=='J2 / J3 / J5 / J6'
    assert viewport.MOUNT_REVERSED in w.mount.toolTip()
    assert 'J2 低于下限 5.00°' in w.hint.text() and 'J3 高于上限 4.00°' in w.hint.text()
    raw_hint=w.hint.text()
    w.reference()
    mounted=w.view.grab().toImage()
    w.mount.click()
    assert w.hint.text()==raw_hint and w.view.q==q
    np.testing.assert_array_equal(w.view.ref,expected)
    np.testing.assert_array_equal(w.view.model_frames(),viewport.chain(q))
    assert w.view.grab().toImage()!=mounted
    w.mount.click()
    assert w.view.grab().toImage()==mounted
    w.reference()
    for source in ('主控缓存','冻结'):
        for roll,status in ((-720.01,'越界'),(-720,'临界'),(-31,'未知'),(31,'未知'),(720,'临界'),(720.01,'越界')):
            q=[8,-62,176,12,22,roll]
            w.display(q,source)
            # Compare wrist-local rotation; upstream display reversals change the global basis.
            frames=w.view.model_frames()
            np.testing.assert_allclose(np.linalg.inv(frames[5])@frames[6],
                                       viewport.transform(0,-roll,(0,0,0)),atol=1e-10)
            assert w.ctrl[5][1].value()==roll and w.states[5][0].text()==status
            assert ('原角越界' in w.hint.text())==(status=='越界')
            if status=='越界':
                msg='低于下限 0.01°' if roll<0 else '高于上限 0.01°'
                assert msg in w.hint.text() and msg in w.states[5][0].toolTip()
            w.mount.click()
            assert w.ctrl[5][1].value()==roll and w.states[5][0].text()==status
            np.testing.assert_allclose(w.view.model_frames(),viewport.chain(q))
            w.mount.click()
    w.display(main.HOME,'示意姿态')
    assert w.mount.isHidden() and not w.view.mounted

def check_hover():
    assert w.windowTitle().startswith('rimi') and len(w.windowIcon().availableSizes())>=6
    assert w.minimumSizeHint().width()<=1060 and w.minimumSizeHint().height()<=700
    view=w.view
    state=(tuple(view.q),view.az,view.el,view.zoom,view.pan)
    assert not w.watch.isActive()
    assert view.v is w.points.view.v and view.i is w.points.view.i
    assert not view.v.flags.writeable and not view.i.flags.writeable
    original=view.grab().toImage()
    with patch.object(viewport,'native',wraps=viewport.native) as raster:
        QTest.mouseMove(view,QPoint(60,182))
        QTest.mouseMove(view,QPoint(411,204))
        a.processEvents()
        assert view.grab().toImage()==original and not raster.called
        assert state==(tuple(view.q),view.az,view.el,view.zoom,view.pan)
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
        w.set_mode(main.MODE_CONTROL)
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
        if page:assert not view._layers
        assert not w.grab().isNull()
    w.hide()
    assert not view._layers and not w.points.view._layers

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
    # After startup a pending J response must not be reused by a manual check.
    sent=[]
    class Device:
        def __init__(self,**kw):pass
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def open(self):pass

    worker=monitor.Monitor()
    def read(dev,phase,pose=False):
        sent.append(pose)
        if len(sent)==4:worker.check.set()
        if len(sent)>=7:worker.stop.set()
        return time.monotonic(),main.HOME
    with patch.object(monitor,'identity',return_value='MOCK'), patch.object(monitor.serial,'Serial',Device):
        worker.request=read
        worker.run()
    assert sent==[False,True,False,False,False,True,False]
    w.demo();w.start()
    assert w.playTimer.isActive()
    w.set_mode(main.MODE_READONLY)
    assert not w.playTimer.isActive()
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
    check_mount_axes()
    check_hover()
    check_files()
    check_peaks()
    check_monitor()
finally:
    w.close()
print('PASS six mount axes, reference, rimi brand, mouse, cache, playback, CSV order, peaks, monitor isolation')
