import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter,QPixmap,QColor,QPen,QIcon
from PySide6.QtCore import Qt,QPointF
a=QApplication([])
im=QPixmap(128,128);im.fill(Qt.transparent);p=QPainter(im);p.setRenderHint(QPainter.Antialiasing)
p.setPen(Qt.NoPen);p.setBrush(QColor('#00ac9c'));p.drawRoundedRect(0,0,128,128,31,31)
p.setPen(QPen(QColor('#f3ffff'),14,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
for x,y,u,v in [(27,100,79,100),(53,100,53,83),(53,83,32,36),(32,36,92,50),(92,50,99,72)]:p.drawLine(x,y,u,v)
p.setPen(QPen(QColor('#edffff'),6));p.setBrush(QColor('#12334f'))
for x,y in [(32,36),(53,83),(92,50)]:p.drawEllipse(QPointF(x,y),12,12)
p.end()
assert im.save('arm.ico','ICO')
