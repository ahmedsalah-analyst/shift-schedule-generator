"""أدوات الجداول: خانة بقيمة مخفية (كود) ونص ظاهر، واختيارات من قائمة، وأرقام."""
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QComboBox, QSpinBox, QStyledItemDelegate, QTableWidgetItem

VALUE = Qt.UserRole
COLORS = {"off": "#E3E5E8", "leave": "#FCE8C8", "requested": "#D8F0DD", "ok": "#DDF2E3", "bad": "#F8D0D0",
          "summary": "#DCE6F1", "readonly": "#F5F7FA"}


_ARABIC = re.compile(r"[\u0600-\u06FF]")
LRM = "\u200e"


class Cell(QTableWidgetItem):
    """«08:00 - 15:00» تتعرض بالترتيب ده حتى في الواجهة العربي: علامة LRM في النص المعروض بس — البيانات زي ما هي."""

    def data(self, role):
        v = super().data(role)
        if role == Qt.DisplayRole and isinstance(v, str) and any(ch.isdigit() for ch in v) and not _ARABIC.search(v):
            return LRM + v
        return v


def cell(text="", value=None, editable=True, bg=None, bold=False, center=True) -> QTableWidgetItem:
    it = Cell("" if text is None else str(text))
    if value is not None:
        it.setData(VALUE, value)
    set_editable(it, editable)
    if bg:
        it.setBackground(QColor(bg))
    if bold:
        f = it.font()
        f.setBold(True)
        it.setFont(f)
    if center:
        it.setTextAlignment(Qt.AlignCenter)
    return it


def set_editable(it: QTableWidgetItem, editable: bool):
    flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
    it.setFlags(flags | Qt.ItemIsEditable if editable else flags)


def set_bg(it: QTableWidgetItem, color):
    it.setBackground(QColor(color) if color else QBrush())


def text(it) -> str:
    return it.text().replace(LRM, "").strip() if it is not None else ""


def value(it) -> str:
    """الكود المخزّن في الخانة (M / Sat / shift…) — ولو مفيش، النص نفسه."""
    if it is None:
        return ""
    v = it.data(VALUE)
    return str(v) if v not in (None, "") else text(it)


def to_int(s) -> int:
    try:
        return max(0, int(float(str(s).strip() or 0)))
    except ValueError:
        return 0


class ComboDelegate(QStyledItemDelegate):
    """اختيار من قائمة. options(index) بترجع [(النص، القيمة)]. show_value: الخانة تعرض القيمة بدل النص."""

    def __init__(self, options, parent=None, show_value=False):
        super().__init__(parent)
        self.options = options
        self.show_value = show_value

    def createEditor(self, parent, option, index):
        cb = QComboBox(parent)
        for label, v in self.options(index):
            cb.addItem(label, v)
        cb.setMaxVisibleItems(20)
        return cb

    def setEditorData(self, cb, index):
        v = index.data(VALUE)
        i = cb.findData(v if v not in (None, "") else index.data(Qt.DisplayRole))
        cb.setCurrentIndex(max(i, 0))

    def setModelData(self, cb, model, index):
        if cb.currentIndex() < 0:
            return
        v = cb.currentData()
        model.setData(index, v, VALUE)
        model.setData(index, v if self.show_value else cb.currentText(), Qt.DisplayRole)


class CountDelegate(QStyledItemDelegate):
    """رقم صحيح من 0 لـ 999."""

    def createEditor(self, parent, option, index):
        sb = QSpinBox(parent)
        sb.setRange(0, 999)
        sb.setAlignment(Qt.AlignCenter)
        sb.setButtonSymbols(QSpinBox.NoButtons)
        return sb

    def setEditorData(self, sb, index):
        sb.setValue(to_int(index.data(Qt.DisplayRole)))
        sb.selectAll()

    def setModelData(self, sb, model, index):
        sb.interpretText()
        model.setData(index, str(sb.value()), Qt.DisplayRole)
