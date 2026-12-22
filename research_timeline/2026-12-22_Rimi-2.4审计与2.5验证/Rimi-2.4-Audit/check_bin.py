"""Rimi 2.4 主控核查。仅运行本地 BIN 的指定函数，禁止串口和枚举。
运行方法见报告。第 1 个参数为 BIN，第 2 个参数为 rimi 源码根目录。
""" 
from pathlib import Path
import struct, hashlib, sys, os
import numpy as np
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(sys.argv[2]).resolve()))
import monitor
def no_device(*args,**kwargs):raise AssertionError('Physical serial access blocked')
monitor.serial.Serial=monitor.present_ports=no_device
import main, economic as ec

from reference_fk import fk
b=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(b).hexdigest()=='488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db'
flash=0x8000000
ram=0x20000000
stop=ram+0x17000
robot=struct.unpack_from('<I',b,0x142a4)[0]

u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
u.mem_map(flash,0x100000);u.mem_write(flash,b)
u.mem_map(ram,0x20000);u.mem_map(0x10000000,0x10000)
u.mem_write(ram,b[0x41ea4:])
u.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20)
u.reg_write(UC_ARM_REG_FPEXC,1<<30)
def p32(p,*x):u.mem_write(p,struct.pack('<'+'I'*len(x),*x))
def call(off,*args):
 for i,x in enumerate(args):u.reg_write(UC_ARM_REG_R0+i,x)
 u.reg_write(UC_ARM_REG_SP,ram+0x1ff00)
 u.reg_write(UC_ARM_REG_LR,stop+1)
 try:u.emu_start(flash+off+1,stop,count=200000)
 except Exception:
  print('stopped at',hex(u.reg_read(UC_ARM_REG_PC)),hex(u.reg_read(UC_ARM_REG_LR)))
  raise
 assert u.reg_read(UC_ARM_REG_PC)==stop,hex(u.reg_read(UC_ARM_REG_PC))

# Only the RTOS queue and allocation calls are stubbed during construction.
cursor=ram+0x11000
def init_stub(u,addr,size,unused):
 global cursor
 if addr==flash+0x22368:
  obj=cursor
  cursor+=(u.reg_read(UC_ARM_REG_R0)+7)&~7
  assert cursor<ram+0x13000
 else:obj=ram+0x13000
 u.reg_write(UC_ARM_REG_R0,obj)
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for off in [0x22368,0xcc90]:
 u.hook_add(UC_HOOK_CODE,init_stub,begin=flash+off,end=flash+off)
call(0x11558,robot,0)
def read(fmt,addr):return struct.unpack('<'+fmt,u.mem_read(addr,struct.calcsize('<'+fmt)))
def joints():return list(read('6f',robot+0x54))
def setq(q):u.mem_write(robot+0x54,struct.pack('<6f',*q))
def pose(q):
 setq(q)
 call(0x12430,robot)
 return read('6f',robot+0x9c)
solver,=read('I',robot+0x16c)
assert np.allclose(np.array(read('6f',solver+4))*1000,ec.DIMENSIONS,rtol=0,atol=0.0001)
assert tuple(joints())==ec.INIT and read('6f',robot+0x84)==ec.INIT
for i in range(6):
 obj,=read('I',robot+0xe4+i*4)
 assert read('B',obj+4)[0]==i+1
 assert read('BB',obj+24)==(int(ec.INVERT[i]),ec.RATIO[i])
 assert read('2f',obj+12)[::-1]==ec.LIMITS[i]
print('PASS controller configuration')

sink=ram+0x15000;cmd=sink+64;send=sink+128
p32(sink,sink+8,0,send+1)
u.mem_write(send,b'\x70\x47')
packets=[]
def tx(u,addr,size,unused):
 p=u.reg_read(UC_ARM_REG_R1);n=u.reg_read(UC_ARM_REG_R2)
 assert n<=64
 packets.append(bytes(u.mem_read(p,n)))
 u.reg_write(UC_ARM_REG_R0,0)
u.hook_add(UC_HOOK_CODE,tx,begin=send,end=send)
def request(line):
 assert line in (b'#GETJPOS\n',b'#GETLPOS\n')
 packets.clear()
 u.mem_write(cmd,line+b'\0')
 call(0x2f50,cmd,len(line),sink)
 return b''.join(packets)

J=b'#GETJPOS\n'; L=b'#GETLPOS\n'
print('initial',request(J),request(L))
ctx=ram+0x14800; hdr=ctx+32; data=ctx+64
p32(ctx,ctx+4,0x40006400)
def feedback(axis,value):
 p32(hdr,(axis<<7)|0x23,0,0,0,8)
 u.mem_write(data,struct.pack('<fBxxx',value,1))
 call(0x14618,ctx,hdr,data)
fresh=u.mem_read(robot,0x178)
freshmotors=u.mem_read(ram+0x11000,cursor-ram-0x11000)
for i in range(6):
 for turns in (-1.,.125,1.,0.):
  feedback(i+1,turns)
  expected=list(ec.INIT)
  expected[i]+=turns*360/ec.RATIO[i]*(-1 if ec.INVERT[i] else 1)
  assert np.allclose(joints(),expected,rtol=0,atol=.00002)
  assert np.allclose(monitor.parse(request(J)),expected,rtol=0,atol=.00501)
print('PASS CAN1 feedback x24')

class CDC:
 def __init__(self):self.buf=b''
 @property
 def in_waiting(self):return len(self.buf)
 def write(self,line):
  assert line in (J,L)
  self.buf=request(line)
  return len(line)
 def read(self,n):
  result,self.buf=self.buf[:n],self.buf[n:]
  return result
dev=CDC()
m=monitor.Monitor()
def poll(ispose):
 m.deadline=monitor.time.monotonic()+5
 return m.request(dev,'mock',ispose)[1]
def check(q):
 setq(q);start=poll(False);reply=poll(True);end=poll(False)
 assert start==end
 predicted=fk(start,ec.DIMENSIONS)
 mm,angle=main.diff(end,reply)
 gap=max(abs((a-b+180)%360-180) for a,b in zip(predicted[3:],reply[3:]))
 return mm,angle,gap,predicted,reply
import itertools
lo,hi=zip(*ec.LIMITS)
samples=[list(ec.INIT),ec.HOME,*itertools.product(*ec.LIMITS),*np.random.default_rng(7481).uniform(lo,hi,(2048,6)).tolist()]
edge=[[30,0,90,0,k/100,0] for k in range(-140,141)]
for title,qs in [('standard',samples),('near',edge)]:
 rows=[check(q) for q in qs]
 arr=np.array([r[:3] for r in rows])
 print(title,len(qs),'max',arr.max(axis=0),'over tolerance',sum((arr[:,0]>.5)|(arr[:,1]>1)),'component>1',sum(arr[:,2]>1))
 assert np.isfinite(arr).all()
 assert np.all(arr[:,0]<=.5) and np.all(arr[:,1]<=1.)
 for i in sorted(set(arr.argmax(axis=0))):
  print("example",qs[i],"errors",arr[i].tolist(),"rimi",rows[i][-2],"controller",rows[i][-1])

# Reuse the firmware's shared line buffer. All test inputs are read-only queries.
# The 16-character test allocates a string. Mirror operator delete for the stub allocator.
def free_stub(u,addr,size,unused):
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,free_stub,begin=flash+0x21ad0,end=flash+0x21ad0)
setq(ec.INIT)
def partial(line,channel):
 assert line in (J[:-1], L[:-1], J,L)
 p32(sink+4,channel)
 packets.clear()
 u.mem_write(cmd,line)
 call(0x2f50,cmd,len(line),sink)
 return b''.join(packets)
for port in (0,1):
 assert not partial(J[:-1],port)
 p32(sink+4,0)
 wrong=poll(True)
 print('partial from',('USB','UART4')[port],'=> L parsed as',wrong)
 assert wrong==list(ec.INIT)
# One node responds, then no new CAN packets arrive.
u.mem_write(robot,bytes(fresh))
u.mem_write(ram+0x11000,bytes(freshmotors))
feedback(1,1)
qold=poll(False)
print('single axis',qold,'repeated',poll(False),'reported error',main.diff(qold,poll(True)))
assert np.allclose(qold,[7.2,-75,180,0,0,0])
qbad=list(ec.INIT);qbad[1]-=.004
setq(qbad)
print('raw J2',joints()[1], 'rounded J2',poll(False)[1],'flags',ec.violations(poll(False)))
app=main.app()
w=main.Studio()
w.display(poll(False),'主控缓存')
print('axis label',w.states[1][0].text())
w.display([30,0,90,0,.78,0],'主控缓存')
print('rimi displayed',[x.text() for x in w.values])
print('BIN',check(w.view.q)[-1])
print('rimi parser extended',monitor.parse(b'ok +1 2 3 4 5 6\n'))
print('angle branch',[(k/100,check([30,0,90,0,k/100,0])[2]) for k in range(-100,101) if check([30,0,90,0,k/100,0])[2]>1])
w.close()
setq(ec.INIT)
misplaced=monitor.parse(request(L))
assert not ec.violations(misplaced)
print('pose parses as in-range angles',misplaced)


# Run the pure planner only. Do not enter MoveJoints or a driver send routine.
def plan(delta):
 setq(ec.INIT)
 for i,q in enumerate(np.array(ec.INIT)+np.array(delta)):
  u.reg_write(UC_ARM_REG_S0+i,struct.unpack('<I',struct.pack('<f',q))[0])
 call(0x11a04,robot)
 return u.reg_read(UC_ARM_REG_R0),read('6f',robot+0x154)
print('MoveJ speed input',read('f',robot+0x14c))
for d in [[1,0,0,0,0,0],[1,0,0,0,0,2],[0]*6]:
 print('delta',d,'plan',plan(d))

assert plan([1,0,0,0,0,0])[1][0]==8.
assert plan([1,0,0,0,0,2])[1][0]==200.
assert np.isnan(plan([0]*6)[1]).all()
# A prior valid plan followed by one invalid point. Check the retained target.
ok,speeds=plan([1,0,0,0,0,0])
previous=read('6f',robot+0x6c)
assert ok and previous==(1.,-75.,180.,0.,0.,0.)
ok,after=plan([171,0,0,0,0,0])
print('out-of-range J1=171',ok,'target retained',read('6f',robot+0x6c),'speeds',after)
assert not ok and previous==read('6f',robot+0x6c) and after==speeds
print('Completed. No serial device or external CAN network used.')

