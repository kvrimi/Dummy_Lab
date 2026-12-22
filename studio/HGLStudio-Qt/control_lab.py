"""Pure offline integer controller and illustrative motor. No device access."""
import math
HZ = 20000
# Seed values are reference examples, never readings or hardware recommendations.
DEFAULT = dict(kp=200, ki=300, kd=250, kv=80, vp=5, vi=30, vd=0,
               current=1000, speed=12000, accel=180000, distance=1600, load=100)
FIELDS = {
    'kp': ('Kp   位置比例',0,2000), 'ki': ('Ki    位置积分',0,2000),
    'kd': ('Kd   速度误差',0,2000), 'kv': ('Kv   速度积分',0,2000),
    'vp': ('Kp   速度比例',0,200), 'vi': ('Ki    速度积分',0,500), 'vd': ('Kd   误差差分',0,200),
    'distance': ('目标位移  /  计数',-10000,10000),
    'speed': ('目标速度或上限  /  计数每秒',1,100000),
    'accel': ('加速度  /  计数每秒²',1,1000000),
    'current': ('电流限幅  /  mA',1,3000), 'load': ('相对惯量  /  %',25,400)
}
def clamp(x,m):
    return max(-m,min(x,m))

class Controller:
    def __init__(self, params, velocity=False):
        self.p=params
        self.velocity=velocity
        self.frac=self.integral=self.previous=0

    def tick(self, pos_error, speed_error):
        p=self.p
        if self.velocity:
            e=clamp(speed_error,1048576)
            prop=p['vp']*e
            inc=p['vi']*e
            deriv=p['vd']*(e-self.previous)
            self.previous=e
            bits=10
        else:
            e=clamp(pos_error,3200)
            v=clamp(speed_error>>7,4000)
            prop=p['kp']*e
            inc=p['ki']*e+p['kv']*v
            deriv=p['kd']*v
            bits=7
        carry,self.frac=divmod(self.frac+inc,1<<bits)
        self.integral=clamp(self.integral+carry,p['current']<<10)
        raw=(prop+self.integral+deriv)>>10
        return clamp(raw,p['current']),abs(raw)>p['current']

def simulate(p,velocity=False):
    """0.8 s, first-order illustrative rotor; position uses a trapezoidal reference."""
    loop=Controller(p,velocity)
    pos=speed=goal=refspeed=0.
    cap=p['speed'];acc=p['accel'];distance=p['distance']
    sign=1 if distance>=0 else -1
    target=cap if velocity else distance
    duration=.8;steps=int(duration*HZ)
    rise=min(cap/acc,math.sqrt(abs(distance)/acc))
    peak=rise*acc
    ramp_end=rise+abs(distance)/peak if peak else 0.
    rows=[];sat=0;maxerr=0;overshoot=0;maxamp=0
    for i in range(steps+1):
        t=i/HZ
        if velocity:
            refspeed=min(cap,t*acc)
        elif t>=ramp_end:
            goal=distance;refspeed=0.
        elif t<rise:
            goal=sign*.5*acc*t*t;refspeed=sign*acc*t
        elif t<ramp_end-rise:
            goal=sign*peak*(t-.5*rise);refspeed=sign*peak
        else:
            left=ramp_end-t
            goal=distance-sign*.5*acc*left*left;refspeed=sign*acc*left
        amp,limited=loop.tick(round(goal)-round(pos),round(refspeed)-round(speed))
        ref,actual=(refspeed,speed) if velocity else (goal,pos)
        sat+=limited;maxamp=max(maxamp,abs(amp))
        maxerr=max(maxerr,abs(ref-actual))
        overshoot=max(overshoot,(actual-target)*(1 if target>=0 else -1))
        if i%10==0:rows.append((t,ref,actual,ref-actual,amp))
        speed+=(30000*amp-160*speed)*100/p['load']/HZ
        pos+=speed/HZ
    return rows,(maxerr,ref-actual,maxamp,sat*100/(steps+1),overshoot,ref==target)
