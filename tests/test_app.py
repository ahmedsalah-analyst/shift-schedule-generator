"""الواجهة: تتشغل من غير شاشة (offscreen) ومن غير نوافذ حوار، وبنجرب نفس اللي المستخدم بيعمله."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import openpyxl  # noqa: E402
import pytest  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402

from shift_app.__main__ import make_app  # noqa: E402
from shift_app.tables import text, value  # noqa: E402
from shift_app.texts import Lang, tr  # noqa: E402
from shift_app.window import RES, RQS, MainWindow  # noqa: E402
from shift_scheduler import DAYS, LEAVE  # noqa: E402

app = make_app(["test"])


@pytest.fixture()
def win():
    Lang.code = "ar"
    w = MainWindow(interactive=False)
    assert w.open_file(w_sample(), ask=False)
    yield w
    w.dirty = False
    w.close()


def w_sample():
    from shift_app.window import resource
    return resource("sample_data", "فريق_تجريبي.xlsx")


def remaining(w):
    return [text(w.t_sum.item(1, c)) for c in range(2, 16)]


def set_cell(t, r, c, v):
    t.item(r, c).setText(str(v))
    app.processEvents()                       # التحديث الحي بيتعمل بعد اللفة دي


def test_sample_opens_balanced_and_ready(win):
    assert win.t_emp.rowCount() == 29 and win.t_rq.rowCount() == 23
    assert remaining(win) == ["0"] * 14
    assert win.review.item(0).text() == tr("all_good")
    assert text(win.t_sum.item(0, 2)) == "14" and text(win.t_sum.item(0, 3)) == "15"


def test_live_remaining_counter_and_blocked_build(win):
    set_cell(win.t_req, 0, 3, int(text(win.t_req.item(0, 3))) + 1)      # بنت زيادة في أول وردية يوم السبت
    assert remaining(win)[1] == "-1"
    assert any(win.review.item(i).text().startswith("✗") for i in range(win.review.count()))
    assert win.generate(sync=True) is False and win.result is None
    set_cell(win.t_req, 0, 3, int(text(win.t_req.item(0, 3))) - 1)
    assert remaining(win) == ["0"] * 14


def test_build_edit_and_export(win, tmp_path):
    assert win.generate(sync=True)
    p, s = win.result
    assert win.tabs.currentIndex() == RES and win.t_sched.rowCount() == 29
    assert tr("manual_ok") == win.lbl_manual.text()
    statuses = [text(win.t_rq.item(r, 6)) for r in range(win.t_rq.rowCount())]
    assert statuses.count("اتنفذ") == 16 and statuses.count("متنفذش") == 7
    # تعديل يدوي: نخلّي أول موظف راحة يوم كان شغال فيه ← مشكلة في التغطية وفي الراحة الأسبوعية
    col = next(3 + k for k, d in enumerate(DAYS) if s.assignment[(p.employees[0].id, d)] != p.off_row.name
               and p.row(s.assignment[(p.employees[0].id, d)]).kind != LEAVE)
    win.t_sched.item(0, col).setData(Qt.UserRole, p.off_row.name)
    win.t_sched.item(0, col).setText(p.off_row.name)
    assert win.lbl_manual.text().startswith("⚠")
    out = tmp_path / "جدول.xlsx"
    assert win.export_schedule(out)
    wb = openpyxl.load_workbook(out)
    assert len(wb.sheetnames) == 3 and wb.worksheets[0].max_row == 30


def test_another_version_keeps_rules(win):
    assert win.generate(sync=True)
    assert win.another(sync=True) and win.seed == 1             # نسخة تانية (seed تاني) ولسه كل القواعد متحققة
    assert win.lbl_manual.text() == tr("manual_ok")


def test_stale_banner_after_editing_inputs(win):
    win.generate(sync=True)
    assert win.lbl_stale.isHidden()
    set_cell(win.t_rq, 0, 5, "ملاحظة جديدة")
    assert not win.lbl_stale.isHidden()


def test_save_and_reopen_round_trip(win, tmp_path):
    before = win.collect()
    out = tmp_path / "بيانات.xlsx"
    assert win.save_data(out) and not win.dirty
    w2 = MainWindow(interactive=False)
    assert w2.open_file(out, ask=False)
    after = w2.collect()
    assert [(e.id, e.name, e.gender) for e in after.employees] == [(e.id, e.name, e.gender) for e in before.employees]
    assert [(r.name, r.kind) for r in after.rows] == [(r.name, r.kind) for r in before.rows]
    assert after.required == before.required
    assert [(q.employee_id, q.day, q.row) for q in after.requests] == [(q.employee_id, q.day, q.row) for q in before.requests]


def test_editing_rows_employees_and_requests(win):
    n_rows, n_emp, n_rq = win.req_n, win.t_emp.rowCount(), win.t_rq.rowCount()
    win.add_row("shift")
    assert win.req_n == n_rows + 1
    win.t_req.setCurrentCell(win.t_req.currentRow(), 0)
    win.delete_rows()
    assert win.req_n == n_rows
    win.add_employee("F")
    assert win.t_emp.rowCount() == n_emp + 1 and remaining(win)[1] == "+1"   # موظفة زيادة ← المتبقي +1
    win.add_request()
    assert win.t_rq.rowCount() == n_rq + 1
    win.t_rq.setCurrentCell(1, 1)
    first, second = value(win.t_rq.item(0, 1)), value(win.t_rq.item(1, 1))
    win.move_request(-1)
    assert (value(win.t_rq.item(0, 1)), value(win.t_rq.item(1, 1))) == (second, first)


def test_changing_a_row_to_leave_makes_it_counted(win):
    r = 0
    win.t_req.item(r, 1).setData(Qt.UserRole, LEAVE)
    win.t_req.item(r, 1).setText("إجازة")
    app.processEvents()
    assert not (win.t_req.item(r, 2).flags() & Qt.ItemIsEditable)
    assert any(x != "0" for x in remaining(win))                 # أماكن الوردية راحت ← الأرقام مش مظبوطة


def test_new_team_in_app_and_as_template(tmp_path):
    Lang.code = "ar"
    w = MainWindow(interactive=False)
    vals = {"male": 3, "female": 2, "shifts": ["صباحي", "مسائي"], "off": "راحة", "leaves": ["سنوي"]}
    w.new_team(vals)
    assert w.t_emp.rowCount() == 5 and w.req_n == 4
    assert remaining(w)[:2] == ["+3", "+2"]                       # لسه مفيش أرقام
    tpl = tmp_path / "قالب.xlsx"
    w.dirty = False
    w.new_team(vals, choice="template", template_path=tpl)
    wb = openpyxl.load_workbook(tpl)
    assert [ws.title for ws in wb.worksheets] == ["الموظفين", "المطلوب", "الطلبات"]


def test_language_switch_keeps_everything(win):
    win.generate(sync=True)
    win.tabs.setCurrentIndex(RQS)
    before = win.collect()
    win.toggle_lang()
    assert Lang.code == "en" and win.layoutDirection() == Qt.LeftToRight
    assert win.collect() == before and win.result is not None
    assert win.tabs.currentIndex() == RQS
    assert text(win.t_rq.item(0, 6)) == "Granted"
    win.toggle_lang()
    assert Lang.code == "ar"


def test_bad_file_reports_error(tmp_path):
    bad = tmp_path / "x.xlsx"
    bad.write_text("not excel")
    w = MainWindow(interactive=False)
    with pytest.raises(RuntimeError):
        w.open_file(bad, sheets=("a", "b", None))


def test_exe_selftest_mode(tmp_path):
    from shift_app.__main__ import selftest
    Lang.code = "ar"
    out = tmp_path / "selftest.xlsx"
    assert selftest(str(out)) == 0 and out.exists()
