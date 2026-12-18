"""النافذة الرئيسية: ① المطلوب ← ② الموظفين ← ③ الطلبات ← ④ الجدول، ولوحة «المراجعة» جنبهم.

الجداول هي مصدر البيانات: collect() بتقراها وترجّع Problem، وأي تعديل بيحدّث العدّادات والمراجعة فوراً.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QSettings, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QColor, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QSizePolicy,
                               QSplitter, QStackedWidget, QTableWidget, QTabWidget, QToolBar, QVBoxLayout, QWidget)

from shift_scheduler import (DAYS, GENDERS, LEAVE, OFF, SHIFT, Employee, Problem, Request, Row, ScheduleError, check,
                             solve)
from shift_scheduler.excel_io import guess_sheets, read_problem, sheet_names, write_input, write_schedule, write_template
from shift_scheduler.validate import ERROR, day_balance, errors, usable_requests, validate

from .dialogs import NewTeamDialog, SheetsDialog
from .tables import COLORS, VALUE, ComboDelegate, CountDelegate, cell, set_bg, set_editable, text, to_int, value
from .texts import Lang, day, gender, msg, tr

DAY_COLS = [(d, g) for d in DAYS for g in GENDERS]          # 14 عمود: السبت ذ، السبت إ، …
KINDS = (SHIFT, OFF, LEAVE)
REQ, EMP, RQS, RES = range(4)                                 # أرقام التبويبات


def resource(*parts) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


class SolveJob(QObject):
    done = Signal(object, object, object)                    # (Problem، Solution، خطأ)

    def __init__(self, p, seed):
        super().__init__()
        self.p, self.seed = p, seed

    def run(self):
        try:
            self.done.emit(self.p, solve(self.p, seed=self.seed), None)
        except Exception as e:                               # noqa: BLE001 — يتعرض للمستخدم
            self.done.emit(self.p, None, e)


class MainWindow(QMainWindow):
    def __init__(self, interactive: bool = True):
        super().__init__()
        self.interactive = interactive                       # False في الاختبارات: من غير رسائل ولا نوافذ حوار
        self.settings = QSettings("ahmedsalah-analyst", "ShiftScheduleGenerator")
        Lang.code = self.settings.value("lang", "ar") if interactive else Lang.code
        self.path = None
        self.extras: list = []
        self.notes: list = []
        self.result = None                                   # (نسخة البيانات اللي اتعمل بيها الجدول، Solution)
        self.seed = 0
        self.dirty = False
        self.req_n = 0
        self._loading = False
        self._thread = None
        self._job = None
        self.resize(1320, 820)
        if interactive and self.settings.value("geometry"):
            self.restoreGeometry(self.settings.value("geometry"))
        self._build()

    # ─────────────────────────── بناء الواجهة ───────────────────────────
    def _build(self):
        QApplication.instance().setLayoutDirection(Qt.RightToLeft if Lang.code == "ar" else Qt.LeftToRight)
        self.setWindowTitle(tr("app"))
        tb = QToolBar()
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.addToolBar(tb)
        self.toolbar = tb

        def act(key, slot, shortcut=None):
            a = QAction(tr(key), self)
            a.triggered.connect(lambda: slot())
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            tb.addAction(a)
            return a

        self.a_new = act("new", self.new_team, "Ctrl+N")
        self.a_open = act("open", self.open_file, "Ctrl+O")
        self.a_save = act("save", self.save_data, "Ctrl+S")
        tb.addSeparator()
        self.a_gen = act("generate", self.generate, "F5")
        tb.widgetForAction(self.a_gen).setObjectName("primary")
        self.a_again = act("again", self.another)
        self.a_export = act("export", self.export_schedule, "Ctrl+E")
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        tb.addWidget(spacer)
        self.a_lang = act("lang", self.toggle_lang)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._welcome_page())
        self.stack.addWidget(self._workspace())
        self.setCentralWidget(self.stack)
        self._update_actions()

    def _welcome_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.addStretch(2)
        title = QLabel(tr("welcome"))
        title.setObjectName("welcomeTitle")
        sub = QLabel(tr("welcome_sub"))
        sub.setObjectName("hint")
        for w in (title, sub):
            w.setAlignment(Qt.AlignCenter)
            lay.addWidget(w)
        row = QHBoxLayout()
        row.addStretch()
        for key, slot in (("new", self.new_team), ("open", self.open_file), ("sample", self.open_sample)):
            b = QPushButton(tr(key))
            b.setObjectName("bigButton")
            b.clicked.connect(lambda _=False, s=slot: s())
            row.addWidget(b)
        row.addStretch()
        lay.addSpacing(24)
        lay.addLayout(row)
        lay.addStretch(3)
        return page

    def _buttons(self, *specs) -> QHBoxLayout:
        row = QHBoxLayout()
        for key, slot in specs:
            if key is None:
                row.addStretch()
                continue
            b = QPushButton(tr(key))
            b.clicked.connect(lambda _=False, s=slot: s())
            row.addWidget(b)
        return row

    def _table(self, heads, widths=None) -> QTableWidget:
        t = QTableWidget(0, len(heads))
        t.setHorizontalHeaderLabels(heads)
        t.verticalHeader().setVisible(False)
        t.setAlternatingRowColors(False)
        t.setSelectionBehavior(QAbstractItemView.SelectItems)
        t.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed |
                          QAbstractItemView.AnyKeyPressed | QAbstractItemView.SelectedClicked)
        h = t.horizontalHeader()
        h.setDefaultAlignment(Qt.AlignCenter)
        for c, w in enumerate(widths or []):
            if w:
                t.setColumnWidth(c, w)
        t.itemChanged.connect(self._edited)
        return t

    def _workspace(self) -> QWidget:
        self.tabs = QTabWidget()
        day_heads = [f"{day(d)}\n{gender(g)}" for d, g in DAY_COLS]

        # ① المطلوب
        self.t_req = self._table([tr("row"), tr("kind")] + day_heads, [170, 115] + [66] * 14)
        self.t_req.setItemDelegateForColumn(1, ComboDelegate(lambda _i: [(msg(k), k) for k in KINDS], self))
        count = CountDelegate(self)
        for c in range(2, 16):
            self.t_req.setItemDelegateForColumn(c, count)
        self.t_sum = self._table([""] * 16, [170, 115] + [66] * 14)        # «عدد الموظفين» و«المتبقي» ثابتين تحت
        self.t_sum.horizontalHeader().hide()
        self.t_sum.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.t_sum.setRowCount(2)
        self.t_sum.setFixedHeight(2 * self.t_sum.verticalHeader().defaultSectionSize() + 4)
        for t in (self.t_req, self.t_sum):
            t.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.t_sum.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.t_req.horizontalScrollBar().valueChanged.connect(self.t_sum.horizontalScrollBar().setValue)
        self.t_req.horizontalHeader().sectionResized.connect(lambda c, _o, w: self.t_sum.setColumnWidth(c, w))
        self.lbl_team_req = QLabel()
        hint = QLabel(tr("required_hint"))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        bar = self._buttons(("add_shift", lambda: self.add_row(SHIFT)), ("add_leave", lambda: self.add_row(LEAVE)),
                            ("delete", self.delete_rows), ("up", lambda: self.move_row(-1)),
                            ("down", lambda: self.move_row(1)), (None, None))
        bar.addWidget(self.lbl_team_req)
        self.tabs.addTab(self._page(hint, bar, self.t_req, self.t_sum), tr("tab_required"))

        # ② الموظفين
        self.t_emp = self._table([tr("id"), tr("name"), tr("gender")], [110, 260, 90])
        self.t_emp.setItemDelegateForColumn(2, ComboDelegate(lambda _i: [(gender(g), g) for g in GENDERS], self))
        self.lbl_team_emp = QLabel()
        bar = self._buttons(("add_male", lambda: self.add_employee("M")), ("add_female", lambda: self.add_employee("F")),
                            ("delete", self.delete_employees), (None, None))
        bar.addWidget(self.lbl_team_emp)
        self.tabs.addTab(self._page(None, bar, self.t_emp), tr("tab_employees"))

        # ③ الطلبات
        self.t_rq = self._table(["#", tr("id"), tr("name"), tr("day"), tr("request"), tr("note"), tr("status"),
                                 tr("reason")], [36, 80, 170, 90, 120, 130, 76, 300])
        self.t_rq.setItemDelegateForColumn(1, ComboDelegate(
            lambda _i: [(f"{e.id} — {e.name}", e.id) for e in self.collect().employees], self, show_value=True))
        self.t_rq.setItemDelegateForColumn(3, ComboDelegate(lambda _i: [(day(d), d) for d in DAYS], self))
        self.t_rq.setItemDelegateForColumn(4, ComboDelegate(
            lambda _i: [(r.name, r.name) for r in self.collect().rows], self, show_value=True))
        self.t_rq.horizontalHeader().setStretchLastSection(True)
        hint = QLabel(tr("requests_hint"))
        hint.setObjectName("hint")
        bar = self._buttons(("add_req", self.add_request), ("delete", self.delete_requests),
                            ("up", lambda: self.move_request(-1)), ("down", lambda: self.move_request(1)), (None, None))
        self.tabs.addTab(self._page(hint, bar, self.t_rq), tr("tab_requests"))

        # ④ الجدول
        self.lbl_stale = QLabel(tr("stale"))
        self.lbl_stale.setObjectName("bannerBad")
        self.lbl_summary = QLabel(tr("no_result"))
        self.lbl_summary.setObjectName("summary")
        self.lbl_manual = QLabel()
        legend = QLabel(tr("legend"))
        legend.setObjectName("hint")
        self.t_sched = self._table([tr("id"), tr("name"), tr("gender")] + [day(d) for d in DAYS],
                                   [76, 180, 60] + [132] * 7)
        sched_rows = ComboDelegate(lambda _i: [(r.name, r.name) for r in self.result[0].rows] if self.result else [],
                                   self, show_value=True)
        for c in range(3, 10):
            self.t_sched.setItemDelegateForColumn(c, sched_rows)
        self.t_cov = self._table([tr("row")] + day_heads, [160] + [70] * 14)
        self.t_cov.setEditTriggers(QAbstractItemView.NoEditTriggers)
        cov_title = QLabel(tr("coverage"))
        cov_title.setObjectName("sectionTitle")
        cov_box = QWidget()
        cl = QVBoxLayout(cov_box)
        cl.setContentsMargins(0, 6, 0, 0)
        cl.addWidget(cov_title)
        cl.addWidget(self.t_cov)
        split = QSplitter(Qt.Vertical)
        split.addWidget(self.t_sched)
        split.addWidget(cov_box)
        split.setSizes([480, 260])
        res = QWidget()
        rl = QVBoxLayout(res)
        top = QHBoxLayout()
        top.addWidget(self.lbl_summary)
        top.addStretch()
        top.addWidget(self.lbl_manual)
        rl.addWidget(self.lbl_stale)
        rl.addLayout(top)
        rl.addWidget(legend)
        rl.addWidget(split, 1)
        self.tabs.addTab(res, tr("tab_result"))
        self.lbl_stale.hide()

        # لوحة المراجعة
        self.review = QListWidget()
        self.review.setWordWrap(True)
        self.review.itemClicked.connect(self._go_to_issue)
        side = self.side = QWidget()
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 0)
        title = QLabel(tr("review"))
        title.setObjectName("sectionTitle")
        sl.addWidget(title)
        sl.addWidget(self.review)
        split = QSplitter(Qt.Horizontal)
        split.addWidget(self.tabs)
        split.addWidget(side)
        split.setStretchFactor(0, 4)
        split.setStretchFactor(1, 1)
        split.setSizes([1060, 280])
        self.tabs.currentChanged.connect(lambda i: self.side.setVisible(i != RES))   # الجدول ياخد العرض كله
        wrap = QWidget()
        QVBoxLayout(wrap).addWidget(split)
        return wrap

    @staticmethod
    def _page(hint, bar, table, footer=None) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        if hint:
            lay.addWidget(hint)
        lay.addLayout(bar)
        lay.addWidget(table, 1)
        if footer:
            lay.setSpacing(6)
            lay.addWidget(footer)
        return w

    # ─────────────────────────── البيانات ⇄ الجداول ───────────────────────────
    def collect(self) -> Problem:
        emps = []
        for r in range(self.t_emp.rowCount()):
            eid = text(self.t_emp.item(r, 0))
            if not eid:
                continue
            extra = {h: text(self.t_emp.item(r, 3 + k)) for k, h in enumerate(self.extras)
                     if text(self.t_emp.item(r, 3 + k))}
            emps.append(Employee(eid, text(self.t_emp.item(r, 1)), value(self.t_emp.item(r, 2)) or "?", extra))
        rows, required = [], {}
        for r in range(self.req_n):
            name = text(self.t_req.item(r, 0))
            if not name:
                continue
            kind = value(self.t_req.item(r, 1)) or SHIFT
            rows.append(Row(name, kind))
            if kind != LEAVE:
                for c, (d, g) in enumerate(DAY_COLS, 2):
                    n = to_int(text(self.t_req.item(r, c)))
                    if n:
                        required[(name, d, g)] = n
        reqs = []
        for r in range(self.t_rq.rowCount()):
            eid = value(self.t_rq.item(r, 1))
            if eid:
                reqs.append(Request(r + 1, eid, value(self.t_rq.item(r, 3)), text(self.t_rq.item(r, 4)),
                                    text(self.t_rq.item(r, 5))))
        return Problem(emps, rows, required, reqs)

    def _load(self, p: Problem, select=None):
        """يملأ الجداول التلاتة من Problem. select = (التبويب، الصف، العمود) يتحدد بعدها."""
        self._loading = True
        try:
            for e in p.employees:
                self.extras += [k for k in e.extra if k not in self.extras]
            T = self.t_req
            T.setRowCount(0)
            T.setRowCount(len(p.rows))
            self.req_n = len(p.rows)
            for i, r in enumerate(p.rows):
                T.setItem(i, 0, cell(r.name, bold=True, center=False))
                T.setItem(i, 1, cell(msg(r.kind), r.kind))
                for c, (d, g) in enumerate(DAY_COLS, 2):
                    T.setItem(i, c, cell(p.need(r.name, d, g)))
            for k, key in enumerate(("count_row", "remaining")):
                self.t_sum.setItem(k, 0, cell(tr(key), editable=False, bg=COLORS["summary"], bold=True, center=False))
                self.t_sum.setItem(k, 1, cell("", editable=False, bg=COLORS["summary"]))
                for c in range(2, 16):
                    self.t_sum.setItem(k, c, cell("", editable=False, bold=True))

            T = self.t_emp
            heads = [tr("id"), tr("name"), tr("gender")] + self.extras
            T.setColumnCount(len(heads))
            T.setHorizontalHeaderLabels(heads)
            T.setRowCount(0)
            T.setRowCount(len(p.employees))
            for r, e in enumerate(p.employees):
                T.setItem(r, 0, cell(e.id))
                T.setItem(r, 1, cell(e.name, center=False))
                T.setItem(r, 2, cell(gender(e.gender) if e.gender in GENDERS else e.gender, e.gender))
                for k, h in enumerate(self.extras):
                    v = e.extra.get(h)
                    T.setItem(r, 3 + k, cell("" if v is None else v))

            T = self.t_rq
            T.setRowCount(0)
            T.setRowCount(len(p.requests))
            for r, q in enumerate(sorted(p.requests, key=lambda x: x.order)):
                T.setItem(r, 0, cell(r + 1, editable=False, bg=COLORS["readonly"]))
                T.setItem(r, 1, cell(q.employee_id, q.employee_id))
                T.setItem(r, 2, cell("", editable=False, bg=COLORS["readonly"], center=False))
                T.setItem(r, 3, cell(day(q.day), q.day))
                T.setItem(r, 4, cell(q.row, q.row))
                T.setItem(r, 5, cell(q.note, center=False))
                T.setItem(r, 6, cell("", editable=False))
                T.setItem(r, 7, cell("", editable=False, center=False))
        finally:
            self._loading = False
        self.refresh()
        if select:
            tab, row, col = select
            self.tabs.setCurrentIndex(tab)
            t = (self.t_req, self.t_emp, self.t_rq)[tab]
            if 0 <= row < t.rowCount():
                t.setCurrentCell(row, col)

    def _edited(self, it):
        if self._loading:
            return
        if it.tableWidget() is self.t_sched:
            self._schedule_edited(it)
            return
        self.dirty = True
        QTimer.singleShot(0, self.refresh)

    # ─────────────────────────── التحديث الحي ───────────────────────────
    def refresh(self):
        if self._loading or self.stack.currentIndex() != 1:
            return
        self._loading = True
        try:
            p = self.collect()
            self._refresh_required(p)
            self._refresh_employees(p)
            self._refresh_requests(p)
            self._refresh_review(p)
            stale = bool(self.result) and p != self.result[0]
            self.lbl_stale.setVisible(stale)
        finally:
            self._loading = False
        self._update_actions()

    def _refresh_required(self, p: Problem):
        T = self.t_req
        genders = {e.id: e.gender for e in p.employees}
        leave_names = {r.name for r in p.leave_rows}
        leave = {}
        for q in usable_requests(p)[0]:
            if q.row in leave_names:
                k = (q.row, q.day, genders[q.employee_id])
                leave[k] = leave.get(k, 0) + 1
        for r in range(self.req_n):
            kind = value(T.item(r, 1)) or SHIFT
            name = text(T.item(r, 0))
            bg = COLORS["leave"] if kind == LEAVE else COLORS["off"] if kind == OFF else None
            set_bg(T.item(r, 0), bg)
            set_bg(T.item(r, 1), bg)
            for c, (d, g) in enumerate(DAY_COLS, 2):
                it = T.item(r, c)
                was_leave = not (it.flags() & Qt.ItemIsEditable)
                if kind == LEAVE:
                    it.setText(str(leave.get((name, d, g), 0)))
                    set_editable(it, False)
                    it.setToolTip(tr("required_hint"))
                else:
                    if was_leave:
                        it.setText("0")
                    set_editable(it, True)
                    it.setToolTip("")
                set_bg(it, COLORS["leave"] if kind == LEAVE else COLORS["off"] if kind == OFF else None)
        bal = day_balance(p)
        for c, (d, g) in enumerate(DAY_COLS, 2):
            self.t_sum.item(0, c).setText(str(p.count(g)))
            set_bg(self.t_sum.item(0, c), COLORS["summary"])
            v = bal[(d, g)]
            it = self.t_sum.item(1, c)
            it.setText("0" if v == 0 else f"{v:+d}")
            set_bg(it, COLORS["ok"] if v == 0 else COLORS["bad"])
        counts = tr("team_counts", m=p.count("M"), f=p.count("F"), t=len(p.employees))
        self.lbl_team_req.setText(counts)
        self.lbl_team_emp.setText(counts)

    def _refresh_employees(self, p: Problem):
        for r in range(self.t_emp.rowCount()):
            it = self.t_emp.item(r, 2)
            set_bg(it, None if value(it) in GENDERS else COLORS["bad"])

    def _refresh_requests(self, p: Problem):
        names = {e.id: e.name for e in p.employees}
        status = {}
        if self.result:
            for rr in self.result[1].requests:
                q = rr.request
                status[(q.employee_id, q.day, q.row)] = rr
        seen = set()
        for r in range(self.t_rq.rowCount()):
            eid = value(self.t_rq.item(r, 1))
            self.t_rq.item(r, 2).setText(names.get(eid, ""))
            key = (eid, value(self.t_rq.item(r, 3)), text(self.t_rq.item(r, 4)))
            rr = status.get(key) if key not in seen else None
            seen.add(key)
            st, why = self.t_rq.item(r, 6), self.t_rq.item(r, 7)
            if rr is None:
                st.setText("")
                why.setText("")
                set_bg(st, None)
            else:
                st.setText(msg("granted" if rr.granted else "refused"))
                why.setText(msg(rr.reason, **rr.params) if rr.reason else "")
                set_bg(st, COLORS["ok"] if rr.granted else COLORS["bad"])

    def _refresh_review(self, p: Problem):
        self.review.clear()
        issues = validate(p)
        for i in issues:
            mark = "✗ " if i.level == ERROR else "⚠ "
            it = QListWidgetItem(mark + msg(i.code, **i.params))
            it.setForeground(QColor("#9B1C1C") if i.level == ERROR else QColor("#8A5A00"))
            it.setData(VALUE, self._issue_target(p, i.code, i.params))
            self.review.addItem(it)
        kinds = {r.name: r.kind for r in p.rows}
        for note in self.notes:
            if note[0] == "guessed_kind" and kinds.get(note[1]) == note[2]:
                it = QListWidgetItem("ℹ " + tr("guessed_kind", name=note[1], kind=msg(note[2])))
                it.setForeground(QColor("#2F4A6D"))
                row = next((i for i, r in enumerate(p.rows) if r.name == note[1]), 0)
                it.setData(VALUE, (REQ, row, 1))
                self.review.addItem(it)
        if not errors(issues):
            it = QListWidgetItem(tr("all_good"))
            it.setForeground(QColor("#1E7A3E"))
            f = it.font()
            f.setBold(True)
            it.setFont(f)
            self.review.insertItem(0, it)

    def _issue_target(self, p, code, params):
        rows = [r.name for r in p.rows]
        if code == "day_unbalanced":
            return (-1, 1, 2 + DAY_COLS.index((params["day"], params["gender"])))           # صف «المتبقي»
        if code == "off_week_unbalanced" and p.off_row:
            return (REQ, rows.index(p.off_row.name), 2 + GENDERS.index(params["gender"]))
        if code in ("bad_gender", "dup_employee"):
            ids = [text(self.t_emp.item(r, 0)) for r in range(self.t_emp.rowCount())]
            return (EMP, ids.index(params["emp"]) if params["emp"] in ids else 0, 2)
        if code.startswith("req_"):
            return (RQS, int(params["order"]) - 1, 1)
        return (EMP if code == "no_employees" else REQ, 0, 0)

    def _go_to_issue(self, it):
        target = it.data(VALUE)
        if not target:
            return
        tab, row, col = target
        self.tabs.setCurrentIndex(max(tab, REQ))
        t = self.t_sum if tab < 0 else (self.t_req, self.t_emp, self.t_rq)[tab]
        if 0 <= row < t.rowCount():
            t.setCurrentCell(row, col)
            t.setFocus()
            if tab < 0:
                self.t_req.horizontalScrollBar().setValue(self.t_sum.horizontalScrollBar().value())

    def _update_actions(self):
        has_data = self.stack.currentIndex() == 1
        busy = self._thread is not None
        for a in (self.a_save, self.a_gen):
            a.setEnabled(has_data and not busy)
        for a in (self.a_again, self.a_export):
            a.setEnabled(bool(self.result) and not busy)
        for a in (self.a_new, self.a_open, self.a_lang):
            a.setEnabled(not busy)

    # ─────────────────────────── تعديل الجداول ───────────────────────────
    def _selected_rows(self, t, limit=None) -> list:
        rows = sorted({i.row() for i in t.selectedIndexes()} | ({t.currentRow()} if t.currentRow() >= 0 else set()))
        return [r for r in rows if limit is None or r < limit]

    def add_row(self, kind):
        p = self.collect()
        base = tr("add_shift" if kind == SHIFT else "add_leave").lstrip("+ ").strip()
        names = {r.name for r in p.rows}
        n = 1
        while f"{base} {n}" in names:
            n += 1
        new = Row(f"{base} {n}", kind)
        if kind == SHIFT:                                     # الورديات قبل الراحة والإجازات
            at = max([i + 1 for i, r in enumerate(p.rows) if r.kind == SHIFT] or [0])
        else:
            at = len(p.rows)
        p.rows.insert(at, new)
        self.dirty = True
        self._load(p, (REQ, at, 0))
        self.t_req.editItem(self.t_req.item(at, 0))

    def delete_rows(self):
        rows = self._selected_rows(self.t_req, self.req_n)
        if not rows:
            return
        p = self.collect()
        gone = {text(self.t_req.item(r, 0)) for r in rows}
        p.rows = [r for r in p.rows if r.name not in gone]
        p.required = {k: v for k, v in p.required.items() if k[0] not in gone}
        self.dirty = True
        self._load(p, (REQ, min(rows[0], max(len(p.rows) - 1, 0)), 0))

    def move_row(self, step):
        rows = self._selected_rows(self.t_req, self.req_n)
        if len(rows) != 1:
            return
        p = self.collect()
        i, j = rows[0], rows[0] + step
        if not (0 <= j < len(p.rows)):
            return
        p.rows[i], p.rows[j] = p.rows[j], p.rows[i]
        self.dirty = True
        self._load(p, (REQ, j, max(self.t_req.currentColumn(), 0)))

    def add_employee(self, g):
        p = self.collect()
        nums = [int(e.id) for e in p.employees if e.id.isdigit()]
        new_id = str(max(nums) + 1 if nums else len(p.employees) + 1)
        at = max([i + 1 for i, e in enumerate(p.employees) if e.gender == g] or [len(p.employees)])
        p.employees.insert(at, Employee(new_id, "", g))
        self.dirty = True
        self._load(p, (EMP, at, 1))
        self.t_emp.editItem(self.t_emp.item(at, 1))

    def delete_employees(self):
        rows = self._selected_rows(self.t_emp)
        if not rows:
            return
        p = self.collect()
        gone = {text(self.t_emp.item(r, 0)) for r in rows}
        p.employees = [e for e in p.employees if e.id not in gone]
        self.dirty = True
        self._load(p, (EMP, min(rows[0], max(len(p.employees) - 1, 0)), 0))

    def add_request(self):
        p = self.collect()
        if not p.employees or not p.rows:
            return
        p.requests.append(Request(len(p.requests) + 1, p.employees[0].id, DAYS[0], p.rows[0].name))
        self.dirty = True
        self._load(p, (RQS, len(p.requests) - 1, 1))

    def delete_requests(self):
        rows = self._selected_rows(self.t_rq)
        if not rows:
            return
        p = self.collect()
        p.requests = [q for q in p.requests if q.order - 1 not in rows]
        self.dirty = True
        self._load(p, (RQS, min(rows[0], max(len(p.requests) - 1, 0)), 1))

    def move_request(self, step):
        rows = self._selected_rows(self.t_rq)
        if len(rows) != 1:
            return
        p = self.collect()
        reqs = sorted(p.requests, key=lambda q: q.order)
        i, j = rows[0], rows[0] + step
        if not (0 <= j < len(reqs)):
            return
        reqs[i], reqs[j] = reqs[j], reqs[i]
        p.requests = [Request(n, q.employee_id, q.day, q.row, q.note) for n, q in enumerate(reqs, 1)]
        self.dirty = True
        self._load(p, (RQS, j, max(self.t_rq.currentColumn(), 1)))

    # ─────────────────────────── فتح / جديد / حفظ ───────────────────────────
    def _can_discard(self) -> bool:
        if not self.dirty or not self.interactive:
            return True
        return QMessageBox.question(self, tr("app"), tr("unsaved")) == QMessageBox.Yes

    def _start(self, p: Problem, path=None, notes=()):
        self.path = Path(path) if path else None
        self.extras = []
        self.notes = list(notes)
        self.result = None
        self.seed = 0
        self.stack.setCurrentIndex(1)
        self._load(p, (REQ, 0, 2))
        self._show_result()
        self.dirty = False
        self.setWindowTitle(f"{self.path.name} — {tr('app')}" if self.path else tr("app"))
        self._update_actions()

    def new_team(self, values=None, choice="app", template_path=None):
        if not self._can_discard():
            return
        if values is None:
            dlg = NewTeamDialog(self)
            if not dlg.exec():
                return
            values, choice = dlg.values(), dlg.choice
        if choice == "template":
            path = template_path or self._ask_save(tr("template_file"))
            if not path:
                return
            try:
                write_template(path, values["male"], values["female"], Lang.code, values["shifts"], values["leaves"],
                               values["off"])
            except OSError as e:
                self._error(tr("save_failed", e=e))
                return
            self._offer_open(path)
            return
        emps = [Employee(str(n + 1), "", "M" if n < values["male"] else "F")
                for n in range(values["male"] + values["female"])]
        rows = [Row(s) for s in values["shifts"]] + [Row(values["off"], OFF)] + [Row(x, LEAVE) for x in values["leaves"]]
        self._start(Problem(emps, rows, {}, []))
        self.dirty = True

    def open_sample(self):
        name = "فريق_تجريبي.xlsx" if Lang.code == "ar" else "sample_team_en.xlsx"
        return self.open_file(resource("sample_data", name), ask=False)

    def open_file(self, path=None, sheets=None, ask=True):
        if not self._can_discard():
            return False
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, tr("open"), self._dir(), tr("xlsx"))
            if not path:
                return False
        try:
            if sheets is None:
                guess = guess_sheets(path)
                if ask and self.interactive:
                    dlg = SheetsDialog(sheet_names(path), guess, self)
                    if not dlg.exec():
                        return False
                    sheets = dlg.values()
                else:
                    sheets = (guess.get("employees"), guess.get("required"), guess.get("requests"))
            p, notes = read_problem(path, *sheets)
        except Exception as e:                               # noqa: BLE001 — أي ملف ممكن يتفتح
            self._error(tr("open_failed", e=e))
            return False
        self._start(p, path, notes)
        return True

    def save_data(self, path=None):
        if self.stack.currentIndex() != 1:
            return False
        path = path or self._ask_save(tr("data_file"))
        if not path:
            return False
        try:
            write_input(path, self.collect(), Lang.code)
        except OSError as e:
            self._error(tr("save_failed", e=e))
            return False
        self.dirty = False
        self.path = Path(path)
        self.setWindowTitle(f"{self.path.name} — {tr('app')}")
        self.statusBar().showMessage(str(path), 6000)
        return True

    def _dir(self) -> str:
        if self.path:
            return str(self.path.parent)
        return self.settings.value("dir", str(Path.home() / "Documents"))

    def _ask_save(self, label) -> str | None:
        stem = self.path.stem if self.path else ""
        name = f"{stem} - {label}.xlsx" if stem and label != tr("data_file") else f"{stem or label}.xlsx"
        path, _ = QFileDialog.getSaveFileName(self, tr("save"), str(Path(self._dir()) / name), tr("xlsx"))
        if not path:
            return None
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        self.settings.setValue("dir", str(Path(path).parent))
        return path

    def _offer_open(self, path):
        if self.interactive and QMessageBox.question(self, tr("app"), tr("saved_open", p=path)) == QMessageBox.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _error(self, text_):
        if self.interactive:
            QMessageBox.warning(self, tr("error"), text_)
        else:
            raise RuntimeError(text_)

    # ─────────────────────────── التوزيع ───────────────────────────
    def generate(self, sync: bool = False):
        if self._thread is not None or self.stack.currentIndex() != 1:
            return False
        p = self.collect()
        if errors(validate(p)):
            self._refresh_review(p)
            if self.interactive:
                QMessageBox.information(self, tr("app"), tr("fix_first"))
            return False
        p = copy.deepcopy(p)
        if sync:
            self._solved(p, solve(p, seed=self.seed), None)
            return True
        self.statusBar().showMessage(tr("solving"))
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self._thread = QThread(self)
        self._job = SolveJob(p, self.seed)
        self._job.moveToThread(self._thread)
        self._thread.started.connect(self._job.run)
        self._job.done.connect(self._solved)
        self._job.done.connect(self._thread.quit)
        self._thread.finished.connect(self._thread_done)
        self._update_actions()
        self._thread.start()
        return True

    def _thread_done(self):
        self._thread.deleteLater()
        self._job.deleteLater()
        self._thread = self._job = None
        QApplication.restoreOverrideCursor()
        self._update_actions()

    def another(self, sync: bool = False):
        if not self.result:
            return False
        self.seed += 1
        return self.generate(sync)

    def _solved(self, p, s, err):
        self.statusBar().clearMessage()
        if err is not None:
            self._error(msg("infeasible") if isinstance(err, ScheduleError) else str(err))
            return
        self.result = (p, s)
        self._show_result()
        self.refresh()
        self.tabs.setCurrentIndex(RES)

    def _show_result(self):
        T = self.t_sched
        self._loading = True
        try:
            T.setRowCount(0)
            if not self.result:
                self.lbl_summary.setText(tr("no_result"))
                self.lbl_manual.setText("")
                self.t_cov.setRowCount(0)
                return
            p, s = self.result
            T.setRowCount(len(p.employees))
            for r, e in enumerate(p.employees):
                T.setItem(r, 0, cell(e.id, editable=False))
                T.setItem(r, 1, cell(e.name, editable=False, center=False))
                T.setItem(r, 2, cell(gender(e.gender), editable=False))
                for k, d in enumerate(DAYS):
                    v = s.assignment.get((e.id, d), "")
                    T.setItem(r, 3 + k, cell(v, v))
        finally:
            self._loading = False
        self._refresh_result()

    def _schedule_edited(self, it):
        p, s = self.result
        e = p.employees[it.row()]
        s.assignment[(e.id, DAYS[it.column() - 3])] = value(it)
        self._refresh_result()
        bad = next((self.t_cov.item(r, c) for r in range(self.t_cov.rowCount()) for c in range(1, 15)
                    if self.t_cov.item(r, c) and self.t_cov.item(r, c).background().color() == QColor(COLORS["bad"])),
                   None)
        if bad:                                                # وريه المشكلة في التغطية على طول
            self.t_cov.scrollToItem(bad)

    def _refresh_result(self):
        if not self.result:
            return
        p, s = self.result
        self._loading = True
        try:
            kinds = {r.name: r.kind for r in p.rows}
            granted = {(rr.request.employee_id, rr.request.day, rr.request.row) for rr in s.requests if rr.granted}
            problems = check(p, s)
            bad_cells = {(x[1], x[2]) for x in problems if x[0] == "wrong_gender_or_day"}
            bad_people = {x[1] for x in problems if x[0] == "weekly_off"}
            T = self.t_sched
            for r, e in enumerate(p.employees):
                set_bg(T.item(r, 1), COLORS["bad"] if e.id in bad_people else None)
                for k, d in enumerate(DAYS):
                    row = s.assignment.get((e.id, d), "")
                    kind = kinds.get(row)
                    color = (COLORS["bad"] if (e.id, d) in bad_cells else
                             COLORS["requested"] if (e.id, d, row) in granted else
                             COLORS["off"] if kind == OFF else COLORS["leave"] if kind == LEAVE else None)
                    set_bg(T.item(r, 3 + k), color)
            cov = s.coverage(p)
            C = self.t_cov
            C.setRowCount(len(p.rows))
            for r, row in enumerate(p.rows):
                C.setItem(r, 0, cell(row.name, editable=False, bold=True, center=False,
                                     bg=COLORS["off"] if row.kind == OFF else COLORS["leave"] if row.kind == LEAVE else None))
                for c, (d, g) in enumerate(DAY_COLS, 1):
                    need, got = cov[(row.name, d, g)]
                    if row.kind == LEAVE:
                        it = cell(got or "", editable=False, bg=COLORS["leave"] if got else None)
                    elif need or got:
                        it = cell(f"{got}/{need}", editable=False, bg=COLORS["ok"] if got == need else COLORS["bad"])
                    else:
                        it = cell("", editable=False)
                    C.setItem(r, c, it)
            n_granted = sum(rr.granted for rr in s.requests)
            self.lbl_summary.setText(tr("summary", n=len(p.employees), g=n_granted, r=len(s.requests), s=s.seconds))
            self.lbl_manual.setText(tr("manual_bad", n=len(problems)) if problems else tr("manual_ok"))
            self.lbl_manual.setObjectName("bannerBad" if problems else "bannerOk")
            self.lbl_manual.style().unpolish(self.lbl_manual)
            self.lbl_manual.style().polish(self.lbl_manual)
        finally:
            self._loading = False

    def export_schedule(self, path=None):
        if not self.result:
            return False
        path = path or self._ask_save(tr("schedule_file"))
        if not path:
            return False
        p, s = self.result
        try:
            write_schedule(path, p, s, Lang.code)
        except OSError as e:
            self._error(tr("save_failed", e=e))
            return False
        self._offer_open(path)
        return True

    # ─────────────────────────── اللغة والقفل ───────────────────────────
    def toggle_lang(self):
        working = self.stack.currentIndex() == 1
        p = self.collect() if working else None
        tab = self.tabs.currentIndex()
        dirty, extras, notes = self.dirty, self.extras, self.notes
        Lang.code = "en" if Lang.code == "ar" else "ar"
        if self.interactive:
            self.settings.setValue("lang", Lang.code)
        self.removeToolBar(self.toolbar)
        self.toolbar.deleteLater()
        self._build()
        if working:
            self.extras, self.notes = extras, notes
            self.stack.setCurrentIndex(1)
            self._load(p)
            self._show_result()
            self.refresh()
            self.tabs.setCurrentIndex(tab)
            if self.path:
                self.setWindowTitle(f"{self.path.name} — {tr('app')}")
        self.dirty = dirty
        self._update_actions()

    def closeEvent(self, event):
        if not self._can_discard():
            event.ignore()
            return
        if self.interactive:
            self.settings.setValue("geometry", self.saveGeometry())
        event.accept()
