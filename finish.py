"""Procedural colour fields for the Qt surface, independent of the CAD scene."""
from functools import lru_cache
import numpy as np
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QImage,QPainter,QPainterPath,QPixmap,QIcon,QColor
from PySide6.QtWidgets import QFrame

@lru_cache(None)
def surface(kind):
    h,w={'deck':(1050,820),'mark':(128,128),'glass':(440,950),'stage':(920,1500)}[kind]
    y,x=np.mgrid[:h,:w].astype('f')
    x/=w
    y/=h
    a=np.array([207,199,231],dtype='f')+0*x[...,None]
    def wash(rgb,mask):
        a[:] += (np.asarray(rgb,dtype='f')-a)*np.clip(mask,0,1)[...,None]
    def spot(cx,cy,rx,ry):
        return np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
    if kind=='stage':
        wash([249,246,255],spot(.48,.39,.45,.73))
        wash([242,202,228],spot(0,.92,.52,.38)*.82)
        wash([203,237,227],spot(.9,.7,.3,.45)*.72)
        wash([233,254,161],spot(.95,.78,.18,.27)*.64)
    elif kind=='glass':
        wash([245,172,215],spot(.16,.55,.59,.87))
        wash([186,245,227],spot(.72,0,.32,.94))
        wash([221,255,98],spot(1,.78,.36,.79))
        wash([249,244,255],.3+0*x)
    else:
        wash([255,170,200],spot(.12,.82,.5,.5))
        wash([175,255,231],spot(.69,.9,.28,.45))
        wash([223,255,74],spot(1,.57,.41,.59))
        u=x*5.3+y*2.6
        v=y*(6 if kind=='mark' else 13)
        sin=np.sin
        r=u+.73*sin(1.8*v+sin(u))+.22*sin(4*u-v)
        z=v+.8*sin(1.55*u-v*.7)+.23*sin(3*v+u)
        oil=sin(1.5*r+sin(z))+sin(z*1.9+.54*sin(2*r))+.28*sin(3*r+2*z)
        mix=np.ones_like(x) if kind=='mark' else np.clip((.305-y+.055*sin(u-1))/.145,0,1)*np.clip((x+.03)/.42,0,1)
        for cut,color,width in [(-1.9,[178,150,246],.36),(-1.1,[171,250,228],.48),(-.58,[211,255,26],.27),(-.29,[255,247,187],.13),(-.14,[158,103,250],.19),(.06,[45,23,61],.22),(.28,[24,23,27],.52),(.95,[9,10,13],.5)]:
            wash(color,mix*np.clip((oil-cut)/width+.5,0,1))
        if kind=='deck':
            wash([244,233,251],np.clip((y-.12)*4,0,.44))
    a+=np.random.default_rng(45).normal(0,1.65,(h,w,1)).astype('f')
    rgb=np.ascontiguousarray(a.clip(0,255),dtype='uint8')
    return QImage(rgb.data,w,h,w*3,QImage.Format_RGB888).copy()

def rounded(p,rect,kind,radius):
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    path=QPainterPath()
    path.addRoundedRect(QRectF(rect),radius,radius)
    p.setClipPath(path)
    p.drawImage(rect,surface(kind))

def mark():
    pix=QPixmap(80,80)
    pix.fill(Qt.transparent)
    p=QPainter(pix)
    rounded(p,pix.rect(),'mark',24)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix

class Panel(QFrame):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
    def paintEvent(self,event):
        p=QPainter(self)
        rounded(p,self.rect(),self.kind,21)
        p.end()



@lru_cache(None)
def transport_icon(pause):
    pix=QPixmap(32,32)
    pix.fill(Qt.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#e2ff8c'))
    if pause:
        for x in (6,19):p.drawRoundedRect(x,5,7,22,2,2)
    else:
        triangle=QPainterPath()
        triangle.moveTo(7,4)
        triangle.lineTo(28,16)
        triangle.lineTo(7,28)
        triangle.closeSubpath()
        p.drawPath(triangle)
    p.end()
    return QIcon(pix)
