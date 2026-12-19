import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter,QPixmap,QColor,QPen,QIcon
from PySide6.QtCore import Qt,QPointF
a=QApplication([])
from finish import rounded
im=QPixmap(128,128)
im.fill(Qt.transparent)
p=QPainter(im)
rounded(p,im.rect(),'mark',34)
p.end()
assert im.save('arm.ico','ICO')
