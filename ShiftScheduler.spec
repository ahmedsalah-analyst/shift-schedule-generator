# بناء ملف exe واحد:   .venv\Scripts\pyinstaller ShiftScheduler.spec --noconfirm
# الناتج: dist\ShiftScheduler.exe
# -*- mode: python ; coding: utf-8 -*-

import glob
import os

import ortools

ORTOOLS_LIBS = [(p, "ortools/.libs") for p in glob.glob(os.path.join(os.path.dirname(ortools.__file__), ".libs", "*.dll"))]

a = Analysis(
    ["run_app.py"],
    pathex=["."],
    binaries=ORTOOLS_LIBS,
    datas=[
        ("assets/icon.png", "assets"),
        ("sample_data/فريق_تجريبي.xlsx", "sample_data"),
        ("sample_data/sample_team_en.xlsx", "sample_data"),
    ],
    hiddenimports=[],
    excludes=["tkinter", "matplotlib", "PIL", "pytest", "IPython", "scipy",
              "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf", "PySide6.QtSvg",
              "PySide6.QtOpenGL", "PySide6.QtDBus"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ShiftScheduler",
    icon="assets/icon.ico",
    console=False,
    upx=False,
)
