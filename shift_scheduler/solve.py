"""التوزيع بـ OR-Tools (CP-SAT) — بدل العشوائي.

القواعد (لازم تتحقق كلها):
  • كل موظف ليه صف واحد بالظبط كل يوم، ومن صفوف نوعه بس.
  • كل وردية وكل يوم راحة: عدد الموظفين فيها = المطلوب بالظبط، لكل نوع.
  • كل موظف ياخد off_per_week يوم راحة في الأسبوع.
  • طلبات الإجازة بتتنفذ كلها (عدد الإجازات أصلاً جاي منها).

الطلبات: بالترتيب، اللي طلب الأول. كل طلب بيتجرّب «فوق» الطلبات اللي اتقبلت قبله؛ لو مينفعش
بيترفض ويتكتب السبب (الوردية اتملت بطلبات أقدم / الراحة اتاخدت في يوم تاني / تعارض).
seed مختلف = جدول تاني صحيح بنفس القواعد والطلبات.
"""
from __future__ import annotations

import time

from ortools.sat.python import cp_model

from .model import DAYS, LEAVE, OFF, Problem, RequestResult, Solution
from .validate import errors, usable_requests, validate


class ScheduleError(ValueError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__("; ".join(i.code for i in issues))


def solve(p: Problem, seed: int = 0, time_limit: float = 20.0) -> Solution:
    issues = errors(validate(p))
    if issues:
        raise ScheduleError(issues)
    t0 = time.perf_counter()
    kept, dropped = usable_requests(p)
    gender = {e.id: e.gender for e in p.employees}
    leave_names = {r.name for r in p.leave_rows}
    leave_req = {(r.employee_id, r.day): r.row for r in kept if r.row in leave_names}

    m = cp_model.CpModel()
    x = {}
    for e in p.employees:
        g = e.gender
        for d in DAYS:
            if (e.id, d) in leave_req:                           # إجازة متطلبة: الصف ده بس
                x[e.id, d, leave_req[e.id, d]] = m.NewConstant(1)
                continue
            today = []
            for r in p.rows:
                if r.kind != LEAVE and p.need(r.name, d, g) > 0:
                    x[e.id, d, r.name] = v = m.NewBoolVar(f"x_{e.id}_{d}_{r.name}")
                    today.append(v)
            m.AddExactlyOne(today)
    for r in p.rows:
        if r.kind == LEAVE:
            continue
        for d in DAYS:
            for g in ("M", "F"):
                lits = [v for (emp, day, row), v in x.items() if row == r.name and day == d and gender[emp] == g]
                if lits or p.need(r.name, d, g):
                    m.Add(sum(lits) == p.need(r.name, d, g))
    off = p.off_row
    if off and p.off_per_week:
        for e in p.employees:
            m.Add(sum(v for (emp, _d, row), v in x.items() if emp == e.id and row == off.name) == p.off_per_week)

    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = seed
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.randomize_search = True

    def feasible(assumptions) -> bool:
        m.ClearAssumptions()
        m.AddAssumptions(assumptions)
        return solver.Solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)

    if not feasible([]):
        from .validate import Issue, ERROR
        raise ScheduleError([Issue(ERROR, "infeasible")])

    accepted, results, taken = [], [], {}
    off_days = {}
    for req in sorted(p.requests, key=lambda r: r.order):
        if req.order in dropped:
            results.append(RequestResult(req, False, dropped[req.order]))
            continue
        if req.row in leave_names:
            results.append(RequestResult(req, True))
            continue
        g = gender[req.employee_id]
        lit = x.get((req.employee_id, req.day, req.row))
        key = (req.row, req.day, g)
        if lit is None:
            results.append(RequestResult(req, False, "not_needed", {"row": req.row, "day": req.day}))
            continue
        if taken.get(key, 0) >= p.need(*key):
            results.append(RequestResult(req, False, "full_by_earlier", {"row": req.row, "day": req.day}))
            continue
        if off and req.row == off.name and len(off_days.get(req.employee_id, [])) >= p.off_per_week:
            results.append(RequestResult(req, False, "off_taken", {"other": off_days[req.employee_id][0]}))
            continue
        if feasible(accepted + [lit]):
            accepted.append(lit)
            taken[key] = taken.get(key, 0) + 1
            if off and req.row == off.name:
                off_days.setdefault(req.employee_id, []).append(req.day)
            results.append(RequestResult(req, True))
        else:
            results.append(RequestResult(req, False, "conflict"))

    m.ClearAssumptions()
    for lit in accepted:
        m.Add(lit == 1)
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):     # مايحصلش: آخر تجربة نجحت بنفس الطلبات
        from .validate import Issue, ERROR
        raise ScheduleError([Issue(ERROR, "infeasible")])
    assignment = {(emp, d): row for (emp, d, row), v in x.items() if solver.Value(v)}
    return Solution(assignment=assignment, requests=results, seconds=round(time.perf_counter() - t0, 2))


def check(p: Problem, s: Solution) -> list:
    """القواعد اتحققت؟ — للاختبارات وللتعديل اليدوي في البرنامج. بيرجّع قائمة مخالفات (فاضية = تمام)."""
    problems = []
    gender = {e.id: e.gender for e in p.employees}
    for e in p.employees:
        for d in DAYS:
            if (e.id, d) not in s.assignment:
                problems.append(("missing", e.id, d))
    cov = s.coverage(p)
    for (row, d, g), (need, got) in cov.items():
        r = p.row(row)
        if r and r.kind != LEAVE and need != got:
            problems.append(("coverage", row, d, g, need, got))
    off = p.off_row
    if off and p.off_per_week:
        for e in p.employees:
            n = sum(1 for d in DAYS if s.assignment.get((e.id, d)) == off.name)
            if n != p.off_per_week:
                problems.append(("weekly_off", e.id, n))
    for (emp, d), row in s.assignment.items():
        r = p.row(row)
        if r and r.kind not in (LEAVE, OFF) and p.need(row, d, gender.get(emp)) == 0:
            problems.append(("wrong_gender_or_day", emp, d, row))
    return problems


__all__ = ["solve", "check", "ScheduleError", "OFF"]
