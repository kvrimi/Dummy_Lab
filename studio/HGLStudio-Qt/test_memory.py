"""Offline tests for compact storage, export windows and session release."""
import csv
import gc
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import weakref

os.environ['QT_QPA_PLATFORM']='offscreen'
import main
import monitor
from PySide6.QtWidgets import QFileDialog,QMessageBox
from telemetry import Frames, Window, raw_rows


def forbidden(*args,**kw):
    raise AssertionError('unexpected device access')


def session(data):
    entry={'name':'offline','data':data,'checks':[],'instance':'','reason':'offline'}
    w.sessions.append(entry)
    d.add_session(entry)


def delayed_rows():
    data=Frames()
    data.append((1.,main.HOME))
    data.append((3.,[1,1,91,1,1,1]))
    rows=Window(data)
    raw=raw_rows(data)
    # Data received while a file dialog is open must not shift the window.
    for k in range(1000):
        data.append((4.+k,main.HOME))
    assert len(rows)==len(list(raw))==2
    assert rows[0][7:]==('',)*6 and rows[-1][7:]==(.5,)*6
    assert Window(data,1)[0][7:]==('',)*6
    assert data.matrix().nbytes==56*len(data)
    assert not data.matrix().flags.writeable


def long_record(file):
    data=Frames()
    data.append((0.,main.HOME))
    session(data)
    d.kind.setCurrentIndex(1)
    assert not d.graph.x
    for i in range(1,50000):
        data.append((i*.125,[0.,0.,90.,0.,0.,10. if i==123 else 0.]))
        if i%1000==0:d.refresh()
    d.refresh()
    assert len(d.snapshot)==50000
    assert max(d.graph.series[-1][1])==80 and min(d.graph.series[-1][1])==-80
    assert len(d.graph.x)<=2000
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(file),'')):
        d.export_raw()
        assert main.load_csv(file)==data
        d.export()
        with file.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f)
            assert len(next(reader))==13 and next(reader)[7:]==['']*6
            assert sum(1 for row in reader if len(row)==13)==49999
    d.window.setCurrentIndex(0)
    assert len(d.snapshot)==81 and d.snapshot[0][7:]==('',)*6
    d.window.setCurrentIndex(2)
    return weakref.ref(data)


def release_record(ref):
    w.session=w.sessions[-1]
    w.log=w.session['data']
    w.worker=monitor.Monitor()
    d.progress()
    assert not d.removeBtn.isEnabled()
    d.remove_session()
    assert len(w.sessions)==1
    w.worker=None
    with patch.object(QMessageBox,'question',return_value=QMessageBox.No):
        d.remove_session()
    assert ref() is not None and len(w.sessions)==1
    with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
        d.remove_session()
    gc.collect()
    assert ref() is None and not w.sessions and not w.log
    assert d.selected() is None and w.session is None
    assert not d.snapshot and not w.save.isEnabled()
    w.set_mode(main.MODE_CONTROL)
    d.refresh()
    assert len(d.snapshot)==len(w.frames)==4


monitor.identity=monitor.serial.Serial=forbidden
a=main.app()
w=main.Studio()
d=w.diag
try:
    delayed_rows()
    with TemporaryDirectory() as tmp:
        release_record(long_record(Path(tmp)/'export.csv'))
finally:
    w.close()
print('PASS 50k rows, append, peak envelope, streaming exports and release')
