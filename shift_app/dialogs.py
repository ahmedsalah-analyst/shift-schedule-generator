"""نافذة «فريق جديد» ونافذة اختيار الشيتات."""
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QPushButton, QSpinBox, QVBoxLayout)

from .texts import Lang, tr

DEFAULT_SHIFTS = "08:00 - 16:00\n12:00 - 20:00\n16:00 - 00:00"


def _lines(widget) -> list:
    return [x.strip() for x in widget.toPlainText().splitlines() if x.strip()]


class NewTeamDialog(QDialog):
    """عدد الذكور والإناث، وأسماء الورديات والراحة والإجازات — كل شركة وأسماءها."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("nt_title"))
        self.setMinimumWidth(460)
        self.choice = None
        self.male, self.female = QSpinBox(), QSpinBox()
        for sb in (self.male, self.female):
            sb.setRange(0, 500)
            sb.setValue(10)
        self.shifts = QPlainTextEdit(DEFAULT_SHIFTS)
        self.shifts.setFixedHeight(110)
        self.off = QLineEdit("OFF" if Lang.code == "en" else "راحة")
        self.leaves = QPlainTextEdit("AL\nSick" if Lang.code == "en" else "سنوي\nمرضي")
        self.leaves.setFixedHeight(80)
        form = QFormLayout()
        form.addRow(tr("nt_male"), self.male)
        form.addRow(tr("nt_female"), self.female)
        form.addRow(tr("nt_shifts"), self.shifts)
        form.addRow(tr("nt_off"), self.off)
        form.addRow(tr("nt_leaves"), self.leaves)
        hint = QLabel(tr("nt_hint"))
        hint.setWordWrap(True)
        hint.setObjectName("hint")
        b_tpl, b_app = QPushButton(tr("nt_template")), QPushButton(tr("nt_app"))
        b_app.setDefault(True)
        b_app.setObjectName("primaryButton")
        b_tpl.clicked.connect(lambda: self._done("template"))
        b_app.clicked.connect(lambda: self._done("app"))
        buttons = QHBoxLayout()
        buttons.addWidget(b_tpl)
        buttons.addStretch()
        buttons.addWidget(b_app)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(hint)
        lay.addLayout(buttons)

    def _done(self, choice):
        if not self.values()["shifts"]:
            self.shifts.setFocus()
            return
        if self.male.value() + self.female.value() == 0:
            self.male.setFocus()
            return
        self.choice = choice
        self.accept()

    def values(self) -> dict:
        seen = set()

        def unique(names):
            out = []
            for n in names:
                if n not in seen:
                    seen.add(n)
                    out.append(n)
            return out

        shifts = unique(_lines(self.shifts))
        off = (unique([self.off.text().strip() or "OFF"]) or ["OFF (2)"])[0]
        return {"male": self.male.value(), "female": self.female.value(), "shifts": shifts, "off": off,
                "leaves": unique(_lines(self.leaves))}


class SheetsDialog(QDialog):
    """أنهي شيت فيه الموظفين، وأنهي فيه المطلوب، وأنهي فيه الطلبات — متقترحة من البرنامج."""

    def __init__(self, sheets: list, guess: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("sh_title"))
        self.setMinimumWidth(380)
        self.combos = {}
        form = QFormLayout(self)
        for key in ("employees", "required", "requests"):
            cb = QComboBox()
            if key == "requests":
                cb.addItem(tr("none"), None)
            for s in sheets:
                cb.addItem(s, s)
            i = cb.findData(guess.get(key))
            cb.setCurrentIndex(i if i >= 0 else 0)
            self.combos[key] = cb
            form.addRow(tr("sh_" + key), cb)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        form.addRow(box)

    def values(self) -> tuple:
        return tuple(self.combos[k].currentData() for k in ("employees", "required", "requests"))
