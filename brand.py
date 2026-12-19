"""Vector artwork shared by the rimi header and all Windows icon sizes."""
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPixmap


def symbol(size):
    image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 64, size / 64)
    p.setPen(Qt.NoPen)
    paper, ink = QColor('#ded4fa'), QColor('#211e28')
    p.setBrush(paper)
    p.drawRoundedRect(QRectF(0, 0, 64, 64), 17, 17)
    # An articulated r. The pivot, upright and end effector share a grid.
    path = QPainterPath()
    path.moveTo(19, 46)
    path.lineTo(19, 22)
    path.moveTo(19, 39)
    path.cubicTo(19, 27, 30, 17, 45, 17)
    p.setPen(QPen(ink, 9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)
    p.setPen(Qt.NoPen)
    p.setBrush(ink)
    p.drawEllipse(QPointF(44, 36), 6.6, 6.6)
    p.end()
    return image


def signature():
    """A custom lowercase wordmark with round cuts at the arm and shoulders."""
    pix = QPixmap(3 * 123, 3 * 40)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(3, 3)
    p.drawImage(QRectF(0, 1, 38, 38), symbol(114))
    p.translate(51, 0)
    white = QColor('#f6f3fe')
    p.setPen(QPen(white, 4.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    letters = QPainterPath()
    for x in (2.5, 19, 30, 64.5):
        letters.moveTo(x, 15.7)
        letters.lineTo(x, 30)
    letters.moveTo(2.5, 24.5)
    letters.cubicTo(2.5, 18.8, 6.1, 15.2, 11, 15.2)
    for x in (30, 42):
        letters.moveTo(x, 22.8)
        letters.cubicTo(x, 13.0, x + 12, 12.3, x + 12, 21.2)
        letters.lineTo(x + 12, 30)
    p.drawPath(letters)
    p.setPen(Qt.NoPen)
    p.setBrush(white)
    for x in (19, 64.5):
        p.drawEllipse(QPointF(x, 8), 2.75, 2.75)
    p.end()
    pix.setDevicePixelRatio(3)
    return pix
