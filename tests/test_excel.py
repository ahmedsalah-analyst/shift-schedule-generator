"""ملفات Excel: القالب، والبيانات التجريبية، وملف بالشكل القديم، والتصدير، وسطر الأوامر."""
import sys
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from make_sample import generate  # noqa: E402
from shift_scheduler import check, solve, validate  # noqa: E402
from shift_scheduler.__main__ import main as cli  # noqa: E402
from shift_scheduler.excel_io import (guess_kind, guess_sheets, read_problem, write_schedule,  # noqa: E402
                                      write_template)
from shift_scheduler.model import LEAVE, OFF, SHIFT  # noqa: E402


@pytest.fixture(scope="module", params=["ar", "en"])
def sample(request, tmp_path_factory):
    path = tmp_path_factory.mktemp(request.param) / "team.xlsx"
    generate(path, request.param)
    return path, request.param


def test_sample_reads_validates_and_solves(sample):
    path, lang = sample
    g = guess_sheets(path)
    assert set(g) == {"employees", "required", "requests"}
    p, notes = read_problem(path, g["employees"], g["required"], g["requests"])
    assert (p.count("M"), p.count("F")) == (14, 15) and notes == []
    assert [r.kind for r in p.rows][-4:] == [OFF, LEAVE, LEAVE, LEAVE]
    assert all(i.level == "warning" for i in validate(p))
    s = solve(p)
    assert check(p, s) == []
    refused = [r for r in s.requests if not r.granted]
    assert 3 <= len(refused) < len(s.requests) and all(r.reason for r in refused)


def test_template_has_the_team_and_live_counters(tmp_path):
    path = tmp_path / "t.xlsx"
    write_template(path, 3, 4, "ar", shifts=["صباحي", "مسائي"], leaves=["سنوي"], off_name="راحة")
    wb = openpyxl.load_workbook(path)
    emp, req, rq = wb.worksheets
    assert [emp.cell(r, 3).value for r in range(2, 9)] == ["M"] * 3 + ["F"] * 4
    assert [req.cell(r, 1).value for r in range(3, 7)] == ["صباحي", "مسائي", "راحة", "سنوي"]
    assert req.cell(2, 3).value == "Sat_M" and req.sheet_view.rightToLeft
    remaining = [c.value for c in req[9]][2:16]
    assert all(str(v).startswith("=") for v in remaining)       # «المتبقي» معادلة لكل يوم ونوع
    p, notes = read_problem(path, emp.title, req.title, rq.title)
    assert [(r.name, r.kind) for r in p.rows] == [("صباحي", SHIFT), ("مسائي", SHIFT), ("راحة", OFF), ("سنوي", LEAVE)]
    assert notes == [] and p.requests == []


def test_old_layout_file_is_understood(tmp_path):
    """نفس شكل ملف الشركة القديم: عناوين إنجليزي، صف أرقام فوق العناوين، ومن غير عمود «النوع»."""
    path = tmp_path / "old.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "non_voice"
    ws.append(["SAP ID", "Name", "Gender", "TL", "GMAIL", "Sat", "Sun"])
    ws.append([101, "A", "m", "T1", "x@y"])
    ws.append([102, "B", "f", "T1", "x@y"])
    sch = wb.create_sheet("schadule")
    sch.append([None] + [0] * 14)
    sch.append(["MCD / Digital"] + [f"{d}_{g}" for d in ("Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri") for g in "MF"])
    sch.append(["8:00 - 3:00"] + [1] * 14)
    sch.append(["OFF"] + [0] * 14)
    sch.append(["AL"] + [1] * 14)
    req = wb.create_sheet("req")
    req.append(["SAP ID", "Name", "Gender", "day", "Schedule", "done"])
    req.append([101, "A", "m", "Sat", "AL", "AL"])
    wb.save(path)
    g = guess_sheets(path)
    assert g == {"employees": "non_voice", "required": "schadule", "requests": "req"}
    p, notes = read_problem(path, "non_voice", "schadule", "req")
    assert [(e.id, e.gender) for e in p.employees] == [("101", "M"), ("102", "F")]
    assert p.employees[0].extra == {"TL": "T1", "GMAIL": "x@y"}
    assert [(r.name, r.kind) for r in p.rows] == [("8:00 - 3:00", SHIFT), ("OFF", OFF), ("AL", LEAVE)]
    assert ("AL", "Sat", "M") not in p.required                # أرقام الإجازة مش بتتقري — بتتحسب من الطلبات
    assert len(notes) == 3 and p.requests[0].row == "AL"


@pytest.mark.parametrize("name, kind", [("8:00 - 3:00", SHIFT), ("Morning", SHIFT), ("OFF", OFF), ("راحة", OFF),
                                        ("AL", LEAVE), ("Sick", LEAVE), ("إجازة سنوي", LEAVE), ("Training", LEAVE)])
def test_kind_guessing(name, kind):
    assert guess_kind(name) == kind


def test_export_has_three_formatted_sheets(sample, tmp_path):
    path, lang = sample
    g = guess_sheets(path)
    p, _ = read_problem(path, g["employees"], g["required"], g["requests"])
    s = solve(p)
    out = tmp_path / "out.xlsx"
    write_schedule(out, p, s, lang)
    wb = openpyxl.load_workbook(out)
    sched, cov, reqs = wb.worksheets
    assert sched.max_row == len(p.employees) + 1 and sched.sheet_view.rightToLeft == (lang == "ar")
    assert sched.cell(1, 4).value in ("الفريق", "Team")                 # الأعمدة الإضافية بتطلع زي ما هي
    days = [sched.cell(2, c).value for c in range(5, 12)]
    assert all(days)
    assert all("/" in str(cov.cell(3, c).value) for c in range(2, 16) if cov.cell(3, c).value)
    assert reqs.max_row == len(p.requests) + 1


def test_cli(sample, tmp_path, capsys):
    path, lang = sample
    out = tmp_path / "cli.xlsx"
    assert cli(["build", str(path), "-o", str(out), "--lang", lang]) == 0 and out.exists()
    assert cli(["template", "-m", "2", "-f", "3", "-o", str(tmp_path / "t.xlsx")]) == 0
    assert cli(["build", str(tmp_path / "missing.xlsx")]) == 2
