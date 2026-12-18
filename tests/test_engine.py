"""المحرّك: التحقق من الأرقام، والتوزيع، و«اللي طلب الأول»، والأسباب."""
import pytest

from shift_scheduler import DAYS, LEAVE, OFF, Employee, Problem, Request, Row, ScheduleError, check, solve, validate
from shift_scheduler.i18n import t


def team(requests=()):
    emps = [Employee(f"M{i}", f"m{i}", "M") for i in range(4)] + [Employee(f"F{i}", f"f{i}", "F") for i in range(5)]
    rows = [Row("Early"), Row("Late"), Row("OFF", OFF), Row("AL", LEAVE), Row("Sick", LEAVE)]
    req = {}
    off = {"M": ["Sat", "Sun", "Mon", "Tue"], "F": ["Sat", "Sun", "Mon", "Tue", "Wed"]}
    for d in DAYS:
        for g, n in (("M", 4), ("F", 5)):
            o = 1 if d in off[g] else 0
            req[("OFF", d, g)] = o
            late = 1 if g == "M" else 0
            req[("Late", d, g)] = late
            req[("Early", d, g)] = n - o - late
    p = Problem(emps, rows, req, [Request(i + 1, *r) for i, r in enumerate(requests)])
    for r in p.requests:            # إجازة متطلبة = مكان أقل في Early نفس اليوم (عشان الأرقام تفضل مظبوطة)
        if r.row in ("AL", "Sick"):
            g = p.employee(r.employee_id).gender
            p.required[("Early", r.day, g)] -= 1
    return p


def test_a_balanced_team_validates_and_solves():
    p = team()
    assert validate(p) == []
    s = solve(p)
    assert check(p, s) == []
    for e in p.employees:                                      # راحة واحدة في الأسبوع لكل موظف
        assert sum(s.assignment[(e.id, d)] == "OFF" for d in DAYS) == 1


def test_unbalanced_days_are_explained():
    p = team()
    p.required[("Early", "Mon", "F")] += 1
    codes = [(i.code, i.params.get("day"), i.params.get("gender"), i.params.get("diff")) for i in validate(p)]
    assert ("day_unbalanced", "Mon", "F", "-1") in codes
    assert ("off_week_unbalanced", None, "F", None) not in codes
    with pytest.raises(ScheduleError):
        solve(p)


def test_weekly_off_must_match_the_team():
    p = team()
    p.required[("OFF", "Sat", "M")] = 0
    p.required[("Early", "Sat", "M")] += 1
    assert any(i.code == "off_week_unbalanced" and i.params["gender"] == "M" for i in validate(p))


def test_first_come_first_served():
    p = team([("M0", "Sat", "Late"), ("M1", "Sat", "Late")])
    s = solve(p)
    a, b = s.requests
    assert a.granted and s.assignment[("M0", "Sat")] == "Late"
    assert not b.granted and b.reason == "full_by_earlier"
    assert t(b.reason, "ar", **b.params) == "«\u200eLate\u200e» يوم السبت اتملت بطلبات أقدم"   # LRM حوالين اسم الوردية
    assert t(b.reason, "en", **b.params) == "«Late» on Saturday was filled by earlier requests"


def test_one_weekly_off_per_employee():
    p = team([("F1", "Sun", "OFF"), ("F1", "Mon", "OFF")])
    s = solve(p)
    assert s.requests[0].granted and not s.requests[1].granted
    assert s.requests[1].reason == "off_taken" and s.requests[1].params["other"] == "Sun"


def test_leave_requests_are_always_granted_and_nobody_gets_unrequested_leave():
    p = team([("F2", "Wed", "AL"), ("M3", "Thu", "Sick")])
    s = solve(p)
    assert all(r.granted for r in s.requests)
    assert s.assignment[("F2", "Wed")] == "AL" and s.assignment[("M3", "Thu")] == "Sick"
    leave_days = [(k, v) for k, v in s.assignment.items() if v in ("AL", "Sick")]
    assert len(leave_days) == 2                                # مفيش حد خد إجازة ماطلبهاش


def test_wrong_gender_shift_and_duplicates_and_unknowns():
    p = team([("F0", "Sat", "Late"), ("M2", "Sun", "Early"), ("M2", "Sun", "Late"), ("X9", "Sun", "Early"),
              ("M1", "Funday", "Early")])
    s = solve(p)
    reasons = [r.reason for r in s.requests]
    assert reasons == ["not_needed", "", "duplicate", "invalid", "invalid"]
    warnings = {i.code for i in validate(p)}
    assert {"req_duplicate", "req_unknown_employee", "req_unknown_day"} <= warnings


def test_same_seed_same_schedule_and_every_seed_is_valid():
    p = team()
    assert solve(p, seed=3).assignment == solve(p, seed=3).assignment     # نفس الملف + نفس الرقم = نفس الجدول
    for seed in (1, 7, 42):
        assert check(p, solve(p, seed=seed)) == []


def test_bad_data_is_reported():
    p = team()
    p.employees.append(Employee("Z", "z", "?"))
    p.employees.append(Employee("M0", "dup", "M"))
    codes = {i.code for i in validate(p)}
    assert {"bad_gender", "dup_employee"} <= codes
    p2 = team()
    p2.rows = [r for r in p2.rows if r.kind != OFF]
    assert "no_off_row" in {i.code for i in validate(p2)}


def test_request_that_leaves_no_day_off_is_a_conflict():
    """الذكور راحتهم السبت→الثلاثاء بس. لو M0 خد وردية في الأربع أيام دول، مش هيلاقي يوم راحة."""
    p = team([("M0", d, "Late") for d in ("Sat", "Sun", "Mon", "Tue")])
    s = solve(p)
    assert [r.granted for r in s.requests] == [True, True, True, False]
    assert s.requests[3].reason == "conflict"
    assert check(p, s) == []


def test_leave_that_blocks_every_day_off_is_reported():
    p = team()
    for d in ("Sat", "Sun", "Mon", "Tue"):                    # M0 إجازة في كل أيام الراحة المتاحة للذكور
        p.requests.append(Request(len(p.requests) + 1, "M0", d, "AL"))
        p.required[("Early", d, "M")] -= 1
    with pytest.raises(ScheduleError) as e:
        solve(p)
    assert e.value.issues[0].code == "infeasible"
