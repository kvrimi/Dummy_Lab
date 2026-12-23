"""Offline J6 screen-direction probe. Run in a fresh Python process."""
import importlib.abc
import importlib.util
import marshal
import math
import os
from pathlib import Path
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1"
studio = Path(__file__).resolve().parents[2] / "studio" / "HGLStudio-Qt"
sys.path.insert(0, str(studio))
packaged = "--exe" in sys.argv
if packaged:
    from PyInstaller.archive.readers import CArchiveReader
    bundle = studio / "dist/2.6/rimi"
    archive = CArchiveReader(str(bundle / "rimi.exe"))
    pyz = archive.open_embedded_archive("PYZ.pyz")
    embedded = {p.stem for p in studio.glob("*.py") if p.stem in pyz.toc} | {"main"}
    assert {"main", "viewport", "monitor", "economic"} <= embedded

    class AppLoader(importlib.abc.MetaPathFinder, importlib.abc.Loader):
        def find_spec(self, fullname, path, target=None):
            if fullname in embedded:
                return importlib.util.spec_from_loader(fullname, self)

        def exec_module(self, module):
            name = module.__name__
            module.__file__ = str(bundle / "_internal" / (name + ".py"))
            code = marshal.loads(archive.extract(name)) if name == "main" else pyz.extract(name)
            exec(code, module.__dict__)

    sys.meta_path.insert(0, AppLoader())

import monitor


def forbidden(*args, **kwargs):
    raise AssertionError("device access")


monitor.identity = monitor.present_ports = monitor.serial.Serial = forbidden
import main
import numpy as np
import viewport
from PySide6.QtCore import QPointF
from PySide6.QtGui import QImage

app = main.app()
ui = main.Studio()
view = ui.view
view.setFixedSize(500, 360)
view.grid = view.labels = False
view.zoom = 3
ui.show()
app.processEvents()
assert ui.mode == main.MODE_READONLY and not ui.worker
assert ui.mount.isChecked() and viewport.MOUNT_AXIS == (1, -1, -1, 1, -1, -1)
assert "J6" in viewport.MOUNT_REVERSED
assert sys.modules["control_sim"].REAL_TX_LOCKED is True
out = studio / "build/j6-exe" / ("exe" if packaged else "source")
out.mkdir(parents=True, exist_ok=True)


def measure(side, roll):
    # At the startup pose the tool points 15 degrees below horizontal.
    q = [0, -75, 180, 0, 0, roll]
    ui.display(q, "主控缓存")
    assert ui.ctrl[5][1].value() == roll and view.q == q
    assert view.mounted == ui.mount.isChecked()
    frames = view.model_frames()
    local = np.linalg.inv(frames[5]) @ frames[6]
    angle = math.degrees(math.atan2(local[2, 1], local[1, 1]))
    expected = -roll if view.mounted else roll
    assert abs(angle - expected) < 1e-7
    axis = frames[6][:3, 0] * side
    view.az = math.atan2(axis[0], -axis[1])
    view.el = math.asin(axis[2])
    a, b = view.az, view.el
    screen = np.array([[math.cos(a), math.sin(a), 0],
                       [math.sin(a)*math.sin(b), -math.cos(a)*math.sin(b), -math.cos(b)]])
    scale = min(view.width()/585, view.height()/466)*view.zoom
    end = viewport.tool_frame(frames)[:3, 3]
    view.pan = QPointF(*(-scale * screen @ (end - [72, 0, 178])))
    image = view.grab().toImage().convertToFormat(QImage.Format_RGBA8888)
    h, w = image.height(), image.width()
    rgb = np.frombuffer(image.bits(), dtype=np.uint8).reshape(h, w, 4)[:, :, :3].astype(int)
    # Measure the actual green tool Y axis, outside the central hub.
    y, x = np.indices((h, w))
    radius = np.hypot(x+.5-w/2, h/2-y-.5)
    # Antialiasing blends the line with the background at half pixels.
    r, g, b = rgb.transpose(2, 0, 1)
    green = (g > r+60) & (g > b+25)
    mask = green & (radius > scale*15) & (radius < scale*33)
    assert mask.sum() >= 8, int(mask.sum())
    theta = math.degrees(math.atan2((h/2-y[mask]-.5).mean(), (x[mask]+.5-w/2).mean()))
    name = "flange" if side == 1 else "back"
    mode = "mounted" if view.mounted else "direct"
    assert image.save(str(out / f"{mode}_{name}_{roll}.png"))
    return theta


try:
    for mounted in (True, False):
        ui.mount.setChecked(mounted)
        for side in (1, -1):
            zero = measure(side, 0)
            for roll in (30, -30):
                delta = (measure(side, roll) - zero + 180) % 360 - 180
                print(f"mounted={mounted} side={side:+} J6={roll:+} screen CCW={delta:+.2f}")
                expected = -roll if mounted else roll
                assert abs(delta - side * expected) < 1.0
    print("PASS", out)
finally:
    ui.close()
