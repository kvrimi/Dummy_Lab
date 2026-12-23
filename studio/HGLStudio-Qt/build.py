"""Build the single Windows rimi package using this checkout's virtual environment."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
DIST = ROOT / "dist" / "2.6"


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def build():
    if not PYTHON.is_file() or not PYTHON.samefile(sys.executable):
        raise SystemExit(r"Use .\.venv\Scripts\python.exe -E -s build.py")
    if not (ROOT / "robot.npz").is_file():
        run(PYTHON, "-E", "-s", "prepare.py")
    run("g++", "-std=c++17", "-O3", "-static", "-shared", "-s", "raster.cpp", "-o", "raster.dll")
    run(PYTHON, "-E", "-s", "icon.py")

    work = ROOT / "build"
    work.mkdir(exist_ok=True)
    # Keep PyInstaller's intermediate executable out of the user-facing package.
    with tempfile.TemporaryDirectory(dir=work, prefix="package-") as temp:
        run(PYTHON, "-E", "-s", "-m", "PyInstaller", "-y", "--windowed", "--onedir",
            "--distpath", DIST, "--workpath", temp, "--specpath", temp,
            "--name", "rimi", "--icon", ROOT / "arm.ico",
            "--add-data", f"{ROOT / 'arm.ico'};.",
            "--add-data", f"{ROOT / 'style.qss'};.",
            "--add-data", f"{ROOT / 'robot.npz'};.",
            "--add-binary", f"{ROOT / 'raster.dll'};.", ROOT / "main.py")
    package = DIST / "rimi"
    for folder in ("licenses", "docs"):
        shutil.copytree(ROOT / folder, package / folder, dirs_exist_ok=True)
    shutil.copy2(ROOT / "README.md", package)
    print(package / "rimi.exe")


if __name__ == "__main__":
    build()
