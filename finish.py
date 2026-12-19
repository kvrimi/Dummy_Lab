"""Procedural colour fields for the Qt surface, independent of the CAD scene."""
from functools import lru_cache
import numpy as np
from PySide6.QtCore import Qt,QRectF,QEvent,QObject,QPointF,QTimer
from PySide6.QtGui import QImage,QPainter,QPainterPath,QPixmap,QIcon,QColor,QRadialGradient
from PySide6.QtWidgets import QFrame

@lru_cache(None)
def surface(kind):
    h,w={'deck':(1050,820),'glass':(440,950),'stage':(920,1500)}[kind]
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
        v=y*13
        sin=np.sin
        r=u+.73*sin(1.8*v+sin(u))+.22*sin(4*u-v)
        z=v+.8*sin(1.55*u-v*.7)+.23*sin(3*v+u)
        oil=sin(1.5*r+sin(z))+sin(z*1.9+.54*sin(2*r))+.28*sin(3*r+2*z)
        mix=np.clip((.305-y+.055*sin(u-1))/.145,0,1)*np.clip((x+.03)/.42,0,1)
        for cut,color,width in [(-1.9,[178,150,246],.36),(-1.1,[171,250,228],.48),(-.58,[211,255,26],.27),(-.29,[255,247,187],.13),(-.14,[158,103,250],.19),(.06,[45,23,61],.22),(.28,[24,23,27],.52),(.95,[9,10,13],.5)]:
            wash(color,mix*np.clip((oil-cut)/width+.5,0,1))
        if kind=='deck':
            wash([244,233,251],np.clip((y-.12)*4,0,.44))
    a+=np.random.default_rng(45).normal(0,1.65,(h,w,1)).astype('f')
    rgb=np.ascontiguousarray(a.clip(0,255),dtype='uint8')
    return QImage(rgb.data,w,h,w*3,QImage.Format_RGB888).copy()

class LightField(QObject):
    """Window-local hover only. The timer sleeps when the surfaces settle."""
    def __init__(self, window, views):
        super().__init__(window)
        self.window = window
        self.layers = [*window.findChildren(Panel), *views]
        for layer in self.layers:
            layer.lighting = self
        self.enabled = True
        self.point = self.trail = self.target = QPointF(.5,.5)
        self.power = self.goal = 0.
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self.advance)
        window.setAttribute(Qt.WA_Hover)
        window.installEventFilter(self)

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind == QEvent.HoverMove and self.enabled and obj.isVisible():
            pos = event.position()
            self.follow(pos.x()/max(1,obj.width()), pos.y()/max(1,obj.height()))
        elif kind in (QEvent.Leave, QEvent.WindowDeactivate):
            self.release()
        elif kind == QEvent.Hide:
            self.reset()
        return False

    def follow(self, x, y):
        if not self.enabled:
            return
        self.target = QPointF(max(0,min(1,x)), max(0,min(1,y)))
        if self.power == 0:
            self.point = self.trail = self.target
        self.goal = 1.
        if not self.timer.isActive():
            self.timer.start()

    def release(self):
        self.goal = 0.
        if self.power and not self.timer.isActive():
            self.timer.start()

    def reset(self):
        self.timer.stop()
        self.power = self.goal = 0.
        self.repaint_layers()

    def set_enabled(self, enabled):
        self.enabled = enabled
        if not enabled:
            self.reset()

    def advance(self):
        if not self.window.isVisible() or self.window.isMinimized():
            self.reset()
            return
        self.point = self.point + (self.target-self.point)*.28
        self.trail = self.trail + (self.point-self.trail)*.16
        self.power += (self.goal-self.power)*.18
        if abs(self.power-self.goal)<.005 and (
                not self.goal or (self.target-self.trail).manhattanLength()
                + (self.target-self.point).manhattanLength()<.001):
            self.power = self.goal
            self.point = self.trail = self.target
            self.timer.stop()
        self.repaint_layers()

    def repaint_layers(self):
        for layer in self.layers:
            if layer.isVisible():
                layer.update()

    def draw(self, painter, widget, kind, rect, image):
        # Parallax only on the ink in the joint panel. Never transform the CAD.
        x,y = self.point.x(),self.point.y()
        energy = self.power
        if kind == 'deck':
            crop = image.width()*.11*energy
            source = QRectF(crop*(1-x), 0, image.width()-crop,
                            image.height()*(1-.09*y*energy))
            painter.drawImage(QRectF(rect), image, source)
        else:
            painter.drawImage(rect,image)
        origin = widget.mapTo(self.window,QPointF())
        def local(pt):
            return QPointF(pt.x()*self.window.width(),pt.y()*self.window.height())-origin

        near = local(self.point)
        tail = local(self.trail)
        width,height = rect.width(),rect.height()
        r = max(160, min(width,height)*.55)
        # A broad counter-moving field, a soft trailing tint and a pearl highlight.
        def bloom(center, radius, palette):
            if not QRectF(rect).adjusted(-radius,-radius,radius,radius).contains(center):
                return
            light = QRadialGradient(center, radius)
            for stop, color, alpha in palette:
                c = QColor(color)
                c.setAlpha(round(alpha*energy))
                light.setColorAt(stop,c)
            painter.fillRect(QRectF(center.x()-radius,center.y()-radius,
                                    2*radius,2*radius),light)
        bloom(QPointF(width*(.92-.75*x),height*(.18+.71*y)),r*1.38,
              [(0,'#b8ffe4',66),(.53,'#b7a1ff',34),(1,'#bea4ff',0)])
        bloom(tail+QPointF(-r*.23,r*.16),r*1.12,
              [(0,'#ff90cd',106),(.48,'#c293ff',58),(1,'#d2b7ff',0)])
        bloom(near+QPointF(r*.16,-r*.06),r,
              [(0,'#fffdef',168),(.22,'#eeff9a',124),(.62,'#91f8e2',68),(1,'#99f5eb',0)])


def rounded(p,widget,kind,radius):
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    path=QPainterPath()
    rect=widget.rect()
    path.addRoundedRect(QRectF(rect),radius,radius)
    p.setClipPath(path)
    light=getattr(widget,'lighting',None)
    if light is not None and light.power:
        light.draw(p,widget,kind,rect,surface(kind))
    else:
        p.drawImage(rect,surface(kind))


class Panel(QFrame):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
    def paintEvent(self,event):
        p=QPainter(self)
        rounded(p,self,self.kind,21)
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
