"""تشغيل البرنامج:  python -m shift_app [ملف.xlsx]"""
import sys

from PySide6.QtGui import QColor, QFont, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from shift_scheduler import __version__

from .window import MainWindow, resource

QSS = """
QToolBar { background: #2F4A6D; border: 0; padding: 6px; spacing: 4px; }
QToolBar QToolButton { color: white; padding: 7px 14px; border-radius: 6px; font-weight: 600; }
QToolBar QToolButton:hover { background: #3E5F8A; }
QToolBar QToolButton:disabled { color: #8496AE; }
QToolBar QToolButton#primary { background: #2E9E5B; }
QToolBar QToolButton#primary:hover { background: #268A4E; }
QToolBar QToolButton#primary:disabled { background: #4B6A8C; color: #8FA6C0; }
QToolBar::separator { background: #4F6E96; width: 1px; margin: 4px 8px; }
QTabWidget::pane { border: 1px solid #C9D2DC; background: white; top: -1px; }
QTabBar::tab { background: #E8EDF3; border: 1px solid #C9D2DC; border-bottom: 0; padding: 8px 20px;
               margin: 0 2px; border-top-left-radius: 6px; border-top-right-radius: 6px; color: #33475F; }
QTabBar::tab:selected { background: white; font-weight: bold; color: #1F2A37; }
QHeaderView::section { background: #2F4A6D; color: white; padding: 5px; border: 0;
                       border-right: 1px solid #4A6588; font-weight: 600; }
QTableWidget { gridline-color: #D5DCE4; selection-background-color: #BFD7F5; selection-color: #1F2A37;
               background: white; }
QPushButton { padding: 6px 14px; border: 1px solid #B8C4D2; border-radius: 6px; background: white; }
QPushButton:hover { background: #EEF3F9; }
QPushButton#bigButton { padding: 16px 28px; font-size: 12pt; font-weight: 600; min-width: 190px; }
QPushButton#primaryButton { background: #2E9E5B; color: white; border-color: #2E9E5B; font-weight: 600; }
QLabel#welcomeTitle { font-size: 22pt; font-weight: bold; color: #2F4A6D; }
QLabel#hint { color: #55657A; }
QLabel#sectionTitle { font-weight: bold; color: #2F4A6D; font-size: 11pt; }
QLabel#summary { font-weight: bold; color: #1E7A3E; font-size: 11pt; }
QLabel#bannerBad { background: #FDECEC; color: #9B1C1C; padding: 6px 10px; border-radius: 5px; }
QLabel#bannerOk { background: #E6F4EA; color: #1E7A3E; padding: 6px 10px; border-radius: 5px; }
QListWidget { background: white; border: 1px solid #C9D2DC; }
QListWidget::item { padding: 6px 4px; border-bottom: 1px solid #EEF1F4; }
"""


def light_palette() -> QPalette:
    """ألوان فاتحة ثابتة — عشان الشكل مايبوظش لو الويندوز على الوضع الغامق."""
    pal = QPalette()
    for role, color in ((QPalette.Window, "#F3F5F8"), (QPalette.WindowText, "#1F2A37"), (QPalette.Base, "#FFFFFF"),
                        (QPalette.AlternateBase, "#F5F7FA"), (QPalette.Text, "#1F2A37"), (QPalette.Button, "#FFFFFF"),
                        (QPalette.ButtonText, "#1F2A37"), (QPalette.Highlight, "#BFD7F5"),
                        (QPalette.HighlightedText, "#1F2A37"), (QPalette.ToolTipBase, "#FFFFFF"),
                        (QPalette.ToolTipText, "#1F2A37"), (QPalette.PlaceholderText, "#8A97A8")):
        pal.setColor(role, QColor(color))
    return pal


def make_app(argv=None) -> QApplication:
    app = QApplication.instance() or QApplication(sys.argv if argv is None else argv)
    app.setStyle("Fusion")
    app.setPalette(light_palette())
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(QSS)
    app.setApplicationName("Shift Schedule Generator")
    app.setApplicationVersion(__version__)
    icon = resource("assets", "icon.png")
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    return app


def selftest(out: str) -> int:
    """فحص سريع للـ exe من غير نافذة: يفتح البيانات التجريبية، يعمل الجدول، ويصدّره. 0 = تمام."""
    from shift_scheduler import check
    w = MainWindow(interactive=False)
    if not w.open_sample() or not w.generate(sync=True):
        return 1
    p, s = w.result
    if check(p, s) or not w.export_schedule(out):
        return 2
    w.dirty = False
    return 0


def main(argv=None) -> int:
    argv = sys.argv if argv is None else argv
    app = make_app(argv)
    if len(argv) > 2 and argv[1] == "--selftest":
        return selftest(argv[2])
    w = MainWindow()
    w.show()
    if len(argv) > 1:
        w.open_file(argv[1])
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
