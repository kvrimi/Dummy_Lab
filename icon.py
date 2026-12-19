"""Build one Windows ICO with independently rasterized icon sizes."""
from pathlib import Path
from struct import pack
from PySide6.QtCore import QBuffer, QIODevice
from brand import symbol

sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
header = bytearray(pack('<HHH', 0, 1, len(sizes)))
images = bytearray()
offset = 6 + 16 * len(sizes)
for size in sizes:
    stream = QBuffer()
    stream.open(QIODevice.WriteOnly)
    if not symbol(size).save(stream, 'PNG'):
        raise RuntimeError('PNG encoding failed')
    blob = bytes(stream.data())
    header.extend(pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32,
                       len(blob), offset + len(images)))
    images.extend(blob)
Path(__file__).with_name('arm.ico').write_bytes(header + images)
