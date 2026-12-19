"""Read-only COM4 worker. No public raw write interface."""
import re,threading,time,winreg,serial
from PySide6.QtCore import QThread,Signal
def identity():
 path=r'SYSTEM\CurrentControlSet\Enum\USB\VID_1209&PID_0D32&MI_00'
 try:
  with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,path) as root:
   for i in range(winreg.QueryInfoKey(root)[0]):
    try:
     with winreg.OpenKey(root,winreg.EnumKey(root,i)+r'\Device Parameters') as sub:
      if winreg.QueryValueEx(sub,'PortName')[0]=='COM4':return True
    except OSError:continue
 except OSError:pass
 return False
def parse(raw):
 if not re.fullmatch(rb'ok(?:[ \t]+[+-]?\d{1,6}(?:\.\d{1,9})?){6}\r?\n',raw):raise ValueError('回包格式不符或超时')
 return list(map(float,raw.split()[1:]))
class Monitor(QThread):
 frame=Signal(object)
 def __init__(self):
  super().__init__();self.stop=threading.Event();self.check=threading.Event();self.reason='已停止监视'
 def run(self):
  try:
   if not identity():raise ValueError('未找到匹配的 COM4 主控')
   with serial.Serial(port=None,baudrate=115200,timeout=.85,write_timeout=.5) as dev:
    dev.port='COM4';dev.dtr=False;dev.rts=False;dev.open()
    if self.stop.wait(.65):return
    def read(pose=False):
     if self.stop.is_set():raise InterruptedError()
     if dev.in_waiting:raise ValueError('存在未请求的数据')
     dev.write(b'#GETLPOS\n' if pose else b'#GETJPOS\n')
     result=parse(dev.read_until(b'\n',128))
     if not pose and max(map(abs,result))>3600:raise ValueError('角度异常')
     return result
    while not self.stop.is_set():
     q=read();test=None
     if self.check.is_set():
      self.check.clear()
      if self.stop.wait(.21):return
      pose=read(True)
      if self.stop.wait(.21):return
      q0=q;q=read();test=(q0,pose)
     self.frame.emit((time.monotonic(),q,test))
     if self.stop.wait(.21):return
  except InterruptedError:pass
  except ValueError as e:self.reason=str(e)
  except Exception:self.reason='串口被占用或通信中断'
