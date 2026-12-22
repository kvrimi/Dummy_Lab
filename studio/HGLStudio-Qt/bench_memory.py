"""Repeatable Windows memory benchmark using a hidden Qt window and simulated CSVs."""
import ctypes as ct
import os
from pathlib import Path
import tempfile
import time
from statistics import median

os.environ['QT_QPA_PLATFORM']='offscreen'
import main
import monitor
from PySide6.QtWidgets import QFileDialog


class Counters(ct.Structure):
    _fields_ = [('size',ct.c_uint32), ('faults',ct.c_uint32)] + [
        (key,ct.c_size_t) for key in
        'peak working peak_paged paged peak_nonpaged nonpaged page peak_page private'.split()]


current=ct.windll.kernel32.GetCurrentProcess
current.restype=ct.c_void_p
get_memory=ct.windll.psapi.GetProcessMemoryInfo
get_memory.argtypes=[ct.c_void_p,ct.POINTER(Counters),ct.c_uint32]


def measure(app,name):
    app.processEvents()
    info=Counters()
    info.size=ct.sizeof(info)
    if not get_memory(current(),ct.byref(info),info.size):
        raise ct.WinError()
    print(f'{name:16s}  {info.working/2**20:7.1f}  {info.private/2**20:7.1f}  {info.peak/2**20:7.1f}',flush=True)


def blocked(*args,**kwargs):
    raise AssertionError('unexpected device access')


def run():
    monitor.identity=monitor.serial.Serial=blocked
    app=main.app()
    print('MiB                  work  private     peak')
    measure(app,'Qt')
    start=time.perf_counter()
    w=main.Studio()
    w.resize(1360,850)
    w.show()
    measure(app,'first paint')
    print('first paint ms',round(1000*(time.perf_counter()-start)))
    w.set_mode(main.MODE_CONTROL)
    w.reference()
    w.view.moving=True
    for i in range(36):
        w.showtime(i/6)
        app.processEvents()
    w.pause()
    measure(app,'playback')
    for i in (1,2,3):
        w.tabs.setCurrentIndex(i)
        app.processEvents()
    measure(app,'four pages')
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'axes.csv'
        with f.open('w',encoding='ascii') as output:
            output.write('time_s,J1_deg,J2_deg,J3_deg,J4_deg,J5_deg,J6_deg\n')
            for k in range(50000):
                output.write(f'{k*.21:.2f},{k%130},{k%60},{40+k%80},{k%90},{k%50},{k%360}\n')
        QFileDialog.getOpenFileName=lambda *args:(str(f),'')
        for i in range(1,4):
            w.import_record()
            assert len(w.diag.snapshot)==50000
            measure(app,f'{i} x 50k')
        w.diag.kind.setCurrentIndex(1)
        samples=[]
        for i in range(7):
            start=time.perf_counter()
            w.diag.refresh()
            samples.append(1000*(time.perf_counter()-start))
        print('50k speed refresh median ms',round(median(samples),2))
        measure(app,'speed')
        w.tabs.setCurrentIndex(0)
        measure(app,'return')
    w.close()


if __name__=='__main__':
    run()
