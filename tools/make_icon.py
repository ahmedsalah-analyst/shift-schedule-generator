"""أيقونة البرنامج: جدول أسبوعي صغير (رمادي = راحة، أخضر = طلب اتنفذ، برتقالي = إجازة).

    python tools/make_icon.py        →  assets/icon.png + assets/icon.ico
"""
import sys
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

ROOT = Path(__file__).resolve().parent.parent


def draw(size=256) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 256
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#2F4A6D"))
    p.drawRoundedRect(QRectF(8 * s, 8 * s, 240 * s, 240 * s), 48 * s, 48 * s)
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(QRectF(40 * s, 52 * s, 176 * s, 160 * s), 16 * s, 16 * s)
    p.setBrush(QColor("#2E9E5B"))                                  # شريط الأيام
    p.drawRoundedRect(QRectF(40 * s, 52 * s, 176 * s, 40 * s), 16 * s, 16 * s)
    p.drawRect(QRectF(40 * s, 72 * s, 176 * s, 20 * s))
    colors = [["#DCE6F1", "#E3E5E8", "#DCE6F1", "#D8F0DD"],
              ["#D8F0DD", "#DCE6F1", "#FCE8C8", "#DCE6F1"],
              ["#DCE6F1", "#DCE6F1", "#E3E5E8", "#DCE6F1"]]
    cw, ch, gap = 34 * s, 28 * s, 8 * s
    x0, y0 = 40 * s + (176 * s - 4 * cw - 3 * gap) / 2, 104 * s
    for r, row in enumerate(colors):
        for c, col in enumerate(row):
            p.setBrush(QColor(col))
            p.drawRoundedRect(QRectF(x0 + c * (cw + gap), y0 + r * (ch + gap), cw, ch), 6 * s, 6 * s)
    p.setBrush(QColor("#FFFFFF"))                                  # حلقتين فوق زي النتيجة
    for x in (84, 172):
        p.drawRoundedRect(QRectF((x - 7) * s, 36 * s, 14 * s, 32 * s), 7 * s, 7 * s)
    p.end()
    return img


def main() -> int:
    QGuiApplication.instance() or QGuiApplication(sys.argv)
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    draw(256).save(str(out / "icon.png"))
    Image.open(out / "icon.png").save(out / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                                              (128, 128), (256, 256)])
    print(f"✓ {out / 'icon.png'}\n✓ {out / 'icon.ico'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
