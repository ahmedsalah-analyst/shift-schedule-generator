# بناء ملف exe واحد:   .venv\Scripts\pyinstaller ShiftScheduler.spec --noconfirm
# الناتج: dist\ShiftScheduler.exe — اتأكد منه بـ:  dist\ShiftScheduler.exe --selftest out.xlsx  (0 = تمام)
# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ["run_app.py"],
    pathex=["."],
    datas=[
        ("assets/icon.png", "assets"),
        ("sample_data/فريق_تجريبي.xlsx", "sample_data"),
        ("sample_data/sample_team_en.xlsx", "sample_data"),
    ],
    hiddenimports=[],
    excludes=["tkinter", "matplotlib", "PIL", "pytest", "IPython", "numpy", "pandas", "sqlite3", "ssl",
              "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf", "PySide6.QtSvg",
              "PySide6.QtOpenGL", "PySide6.QtDBus"],
    noarchive=False,
)

# اللي البرنامج مش محتاجه (بيصغّر الـ exe): OpenGL الاحتياطي، وإضافات الصور والشبكة في Qt، والتشفير
DROP = ("opengl32sw", "qdirect2d", "qtiff", "qjpeg", "qwebp", "qgif", "qicns", "qwbmp", "qpdf", "qsvg", "qtga",
        "qnetworklistmanager", "qcertonlybackend", "qschannelbackend", "qopensslbackend", "Qt6Network", "Qt6Svg",
        "Qt6Pdf", "libcrypto", "libssl", "_ssl", "_hashlib", "sqlite3", "_sqlite3")
keep = lambda entry: not any(d.lower() in entry[0].lower().replace("\\", "/").split("/")[-1] for d in DROP)
a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if not d[0].replace("\\", "/").startswith("PySide6/translations")]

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
