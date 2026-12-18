"""صور الـ README والـ GIF — من البرنامج نفسه، بالبيانات الوهمية (من غير ما نافذة تظهر على الشاشة).

    python tools/make_screens.py      →  docs/images/*.png + docs/images/demo.gif
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from PySide6.QtCore import QBuffer, QIODevice, Qt  # noqa: E402

from shift_app.__main__ import make_app  # noqa: E402
from shift_app.dialogs import NewTeamDialog  # noqa: E402
from shift_app.tables import text  # noqa: E402
from shift_app.texts import Lang  # noqa: E402
from shift_app.window import EMP, REQ, RES, RQS, MainWindow  # noqa: E402

OUT = ROOT / "docs" / "images"
SIZE = (1320, 780)
app = make_app(["screens"])


def pil(widget) -> Image.Image:
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    widget.grab().save(buf, "PNG")
    from io import BytesIO
    return Image.open(BytesIO(bytes(buf.data()))).convert("RGB")


def window(lang) -> MainWindow:
    Lang.code = lang
    w = MainWindow(interactive=False)
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.resize(*SIZE)
    w.show()
    app.processEvents()
    return w


def settle():
    for _ in range(3):
        app.processEvents()


def set_count(w, r, c, v):
    w.t_req.setCurrentCell(r, c)
    w.t_req.item(r, c).setText(str(v))
    settle()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    frames = []                                               # (صورة، مدة بالملّي ثانية)

    w = window("ar")
    frames.append((pil(w), 1400))
    w.open_sample()
    settle()
    pil(w).save(OUT / "required.png")
    frames.append((pil(w), 1800))
    r, c = 6, 3                                               # وردية 15:00 - 22:00 يوم السبت (إناث)
    old = int(text(w.t_req.item(r, c)))
    set_count(w, r, c, old + 1)
    pil(w).save(OUT / "unbalanced.png")
    frames.append((pil(w), 2200))
    set_count(w, r, c, old)
    frames.append((pil(w), 1200))
    w.tabs.setCurrentIndex(RQS)
    settle()
    frames.append((pil(w), 1500))
    w.generate(sync=True)
    settle()
    pil(w).save(OUT / "schedule.png")
    frames.append((pil(w), 2400))
    # تعديل يدوي: أول موظف ياخد راحة يوم الاتنين → التغطية تحمر
    p, s = w.result
    item = w.t_sched.item(0, 5)
    before = item.data(Qt.UserRole)
    w.t_sched.setCurrentCell(0, 5)
    item.setData(Qt.UserRole, p.off_row.name)
    item.setText(p.off_row.name)
    settle()
    pil(w).save(OUT / "manual_edit.png")
    frames.append((pil(w), 2400))
    item.setData(Qt.UserRole, before)
    item.setText(before)
    settle()
    w.tabs.setCurrentIndex(RQS)
    settle()
    pil(w).save(OUT / "requests.png")
    frames.append((pil(w), 2400))
    w.toggle_lang()
    w.tabs.setCurrentIndex(RES)
    settle()
    frames.append((pil(w), 2000))
    w.dirty = False
    w.close()

    w = window("en")
    w.open_sample()
    w.generate(sync=True)
    settle()
    pil(w).save(OUT / "schedule_en.png")
    w.tabs.setCurrentIndex(REQ)
    settle()
    pil(w).save(OUT / "required_en.png")
    w.tabs.setCurrentIndex(EMP)
    w.dirty = False
    w.close()

    Lang.code = "ar"
    host = window("ar")
    d = NewTeamDialog(host)
    d.setAttribute(Qt.WA_DontShowOnScreen)
    d.show()
    settle()
    pil(d).save(OUT / "new_team.png")
    host.close()

    width = 1000
    imgs = [im.resize((width, round(im.height * width / im.width)), Image.LANCZOS) for im, _ in frames]
    pal = imgs[2].quantize(colors=128, method=Image.MEDIANCUT)
    gif = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
    gif[0].save(OUT / "demo.gif", save_all=True, append_images=gif[1:], duration=[d for _, d in frames], loop=0,
                optimize=True)
    for f in sorted(OUT.iterdir()):
        print(f"✓ {f.relative_to(ROOT)}  {f.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    os.environ.pop("QT_QPA_PLATFORM", None)                    # خطوط الويندوز الحقيقية
    sys.exit(main())
