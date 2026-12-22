"""Read-only COM4 monitor. No motion, configuration, auto-reconnect or raw TX API."""
import ctypes as ct
import re
import threading
import time
from collections import deque
import serial
from serial.tools import list_ports_windows as win
from PySide6.QtCore import QThread,Signal

PORT = 'COM4'
PREFIX = 'USB\\VID_1209&PID_0D32&MI_00\\'
GAP, WRITE, READ = .21, .50, .85
OPEN_BUDGET, GROUP_BUDGET = 5., 5.
FRAME_AGE = 1.60

def present_ports():
    """Use only present devices. pySerial's normalized hwid can omit MI_00."""
    for name in ('Ports','Modem'):
        classes = (win.GUID * 16)()
        count = win.DWORD()
        if not win.SetupDiClassGuidsFromName(name, classes, len(classes), ct.byref(count)):
            raise ct.WinError()
        for guid in classes[:count.value]:
            handle = win.SetupDiGetClassDevs(ct.byref(guid),None,None,win.DIGCF_PRESENT)
            if not handle or handle==ct.c_void_p(-1).value:
                raise ct.WinError()
            try:
                info = win.SP_DEVINFO_DATA()
                info.cbSize = ct.sizeof(info)
                i = 0
                while win.SetupDiEnumDeviceInfo(handle,i,ct.byref(info)):
                    i += 1
                    key = win.SetupDiOpenDevRegKey(handle,ct.byref(info),win.DICS_FLAG_GLOBAL,0,win.DIREG_DEV,win.KEY_READ)
                    port = ct.create_unicode_buffer(256)
                    length = win.ULONG(ct.sizeof(port))
                    try:
                        if win.RegQueryValueEx(key,'PortName',None,None,ct.byref(port),ct.byref(length)):
                            continue
                    finally:
                        win.RegCloseKey(key)
                    if port.value.upper() != PORT:
                        continue
                    uid = ct.create_unicode_buffer(512)
                    if not win.SetupDiGetDeviceInstanceId(handle,ct.byref(info),uid,len(uid),None):
                        raise ct.WinError()
                    yield port.value.upper(), uid.value.upper()
            finally:
                win.SetupDiDestroyDeviceInfoList(handle)

def identity():
    ids = [uid for port,uid in present_ports() if port == PORT]
    if len(ids)==1 and ids[0].startswith(PREFIX) and len(ids[0])>len(PREFIX):
        return ids[0]
    return None

def parse(raw):
    # Respond("ok %.2f ...") followed by CRLF, including possible -0.00.
    if not re.fullmatch(rb'ok(?: -?(?:0|[1-9]\d{0,5})\.\d{2}){6}\r\n',raw):
        raise ValueError('回包格式不符')
    return list(map(float,raw.split()[1:]))

class Monitor(QThread):
    frame = Signal(object)
    def __init__(self):
        super().__init__()
        self.stop = threading.Event()
        self.check = threading.Event()
        self.reason = '已停止监视'
        self.last_reply = 0.
        self.phase = '核对设备'
        self.deadline = time.monotonic()+OPEN_BUDGET
        self.instance = None
        self.recent = deque(maxlen=4)

    def guard(self):
        if self.stop.is_set():
            raise InterruptedError()
        if time.monotonic() > self.deadline:
            raise ValueError(self.phase+'超时')

    def wait_gap(self):
        if self.stop.wait(GAP):
            raise InterruptedError()

    def request(self, dev, phase, pose=False):
        self.phase = phase
        self.guard()
        if pending := dev.in_waiting:
            self.recent.append((time.monotonic(),'非请求',dev.read(min(128,pending))))
            raise ValueError(phase+'前存在未请求数据')
        self.guard()
        command = b'#GETLPOS\n' if pose else b'#GETJPOS\n'
        start = time.monotonic()
        if dev.write(command) != len(command):
            raise ValueError(phase+'请求发送不完整')
        if time.monotonic()-start > WRITE:
            raise ValueError(phase+'写超时')
        end = time.monotonic()+READ
        raw = bytearray()
        # A short read quantum bounds cancellation even if a line trickles in.
        try:
            while len(raw)<128:
                self.guard()
                raw.extend(dev.read(1))
                stamp = time.monotonic()
                if stamp>end:
                    raise ValueError(phase+'读超时')
                if raw.endswith(b'\n'):
                    break
        finally:
            self.recent.append((time.monotonic(),phase,bytes(raw)))
        self.guard()
        if pending := dev.in_waiting:
            self.recent.append((time.monotonic(),'多余',dev.read(min(128,pending))))
            raise ValueError(phase+'回包后有多余数据')
        result = parse(bytes(raw))
        if not pose and max(map(abs,result))>3600:
            raise ValueError('关节数据超出解析范围')
        if pose and (abs(result[3])>180 or abs(result[4])>90 or abs(result[5])>180):
            raise ValueError('位姿角超出固件输出范围')
        self.last_reply = stamp
        return stamp,result

    def run(self):
        opened = False
        try:
            self.instance = identity()
            if not self.instance:
                raise ValueError('当前 COM4 未唯一匹配预期 USB 接口')
            self.guard()
            self.phase = '打开 COM4'
            with serial.Serial(port=None,baudrate=115200,timeout=.035,write_timeout=WRITE) as dev:
                dev.port=PORT
                dev.dtr=dev.rts=False
                self.guard()
                dev.open()
                opened = True
                if self.stop.wait(.65):
                    return
                if identity()!=self.instance:
                    raise ValueError('COM4 实例已变化')
                self.guard()
                initial = True
                while not self.stop.is_set():
                    start = time.monotonic()
                    self.deadline = start+WRITE+READ+.25
                    # A check starts with a fresh J request issued after the click.
                    checking = initial or self.check.is_set()
                    if checking:
                        self.check.clear()
                        self.deadline = start+GROUP_BUDGET
                    first,q = self.request(dev,'关节')
                    frame = (first,q,None)
                    if checking:
                        self.phase = '核对位姿'
                        self.wait_gap()
                        middle,p = self.request(dev,'核对位姿',True)
                        self.wait_gap()
                        last,end = self.request(dev,'复核关节')
                        # Publish atomically. Never let a partial group move the model.
                        frame = (last,end,(q,p,first,middle,tuple(self.recent)[-3:],initial))
                        initial = False
                    # Publish the next timeout before notifying the GUI.
                    self.deadline = time.monotonic()+GAP+.45
                    self.phase = '轮询间隔'
                    self.frame.emit(frame)
                    self.wait_gap()
                    self.guard()
        except InterruptedError:
            pass
        except Exception as exc:
            if self.stop.is_set():
                return
            if isinstance(exc,ValueError):
                self.reason = str(exc)
            elif isinstance(exc,serial.SerialTimeoutException):
                self.reason = self.phase+'写超时'
            elif opened:
                self.reason = '设备断开或串口 I/O 失败'
            elif self.phase=='核对设备':
                self.reason = '无法枚举当前 USB 接口'
            else:
                self.reason = 'COM4 打开失败，请检查占用或权限'
            self.reason += '  ·  '+str(exc)[:100] if not isinstance(exc,ValueError) else ''
