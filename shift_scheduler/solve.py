"""التوزيع — من غير مكتبات خارجية (بايثون بس).

القواعد (لازم تتحقق كلها):
  • كل موظف ليه صف واحد بالظبط كل يوم، ومن صفوف نوعه بس.
  • كل وردية وكل يوم راحة: عدد الموظفين فيها = المطلوب بالظبط، لكل نوع.
  • كل موظف ياخد off_per_week يوم راحة في الأسبوع.
  • طلبات الإجازة بتتنفذ كلها (عدد الإجازات أصلاً جاي منها).

إزاي: كل نوع (ذكور / إناث) لوحده. الحاجة الوحيدة اللي بتربط الأيام ببعض هي الراحة الأسبوعية، فبنوزّعها
الأول كـ «تدفّق أقصى» (max-flow): كل موظف محتاج off_per_week يوم، وكل يوم فيه عدد أماكن راحة، والموظف
مايترحش يوم هو متثبّت فيه على حاجة تانية. لو التدفّق ملا كل الأماكن يبقى فيه جدول. بعد كده كل يوم لوحده:
الباقيين بيتوزّعوا على الأماكن الفاضية في الورديات — والأرقام دايماً بتطلع مظبوطة لأن validate اتأكد إن
الموظفين = الورديات + الراحة + الإجازات.

الطلبات: بالترتيب، اللي طلب الأول. كل طلب بيتجرّب «فوق» الطلبات اللي اتقبلت قبله؛ لو مينفعش بيترفض ويتكتب
السبب (الوردية اتملت بطلبات أقدم / الراحة اتاخدت في يوم تاني / مش مطلوبة / تعارض).
seed مختلف = جدول تاني صحيح بنفس القواعد والطلبات.
"""
from __future__ import annotations

import random
import time

from .model import DAYS, GENDERS, LEAVE, OFF, Problem, RequestResult, Solution
from .validate import ERROR, Issue, errors, usable_requests, validate


class ScheduleError(ValueError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__("; ".join(i.code for i in issues))


def _place_offs(emps, fixed, p, g, off, rng=None):
    """{موظف: [أيام الراحة]} لو ينفع تتوزّع الراحة على أماكنها كلها، وإلا None.

    تدفّق أقصى بمسارات زيادة (augmenting paths) — الشبكة صغيرة: موظفين × 7 أيام.
    """
    need = {e: p.off_per_week - sum(1 for d in DAYS if fixed.get((e, d)) == off) for e in emps}
    cap = {d: p.need(off, d, g) - sum(1 for e in emps if fixed.get((e, d)) == off) for d in DAYS}
    if any(v < 0 for v in need.values()) or any(v < 0 for v in cap.values()):
        return None
    allowed = {e: [d for d in DAYS if (e, d) not in fixed and p.need(off, d, g) > 0] for e in emps}
    order = list(emps)
    if rng:
        rng.shuffle(order)
        for e in order:
            rng.shuffle(allowed[e])
    who = {d: [] for d in DAYS}                     # الموظفين اللي اتحطّوا راحة في كل يوم
    days = {e: [] for e in emps}

    def augment(e, seen) -> bool:
        for d in allowed[e]:
            if d in seen or d in days[e]:
                continue
            seen.add(d)
            if len(who[d]) < cap[d]:
                who[d].append(e)
                days[e].append(d)
                return True
            for other in list(who[d]):                 # نزحزح حد من اليوم ده ليوم تاني
                if augment(other, seen):
                    who[d].remove(other)
                    days[other].remove(d)
                    who[d].append(e)
                    days[e].append(d)
                    return True
        return False

    for e in order:
        for _ in range(need[e]):
            if not augment(e, set()):
                return None
    if any(len(who[d]) != cap[d] for d in DAYS):
        return None
    return days


def _feasible(p, gender, fixed, off) -> bool:
    for g in GENDERS:
        emps = [e.id for e in p.employees if e.gender == g]
        if off and _place_offs(emps, fixed, p, g, off) is None:
            return False
    return True


def _build(p, gender, fixed, off, rng) -> dict:
    """الجدول النهائي: الراحة بالتدفّق، وبعدين كل يوم الباقيين على الأماكن الفاضية."""
    assignment = dict(fixed)
    rows = [r.name for r in p.rows if r.kind != LEAVE and r.name != off]
    for g in GENDERS:
        emps = [e.id for e in p.employees if e.gender == g]
        if off:
            for e, ds in _place_offs(emps, fixed, p, g, off, rng).items():
                for d in ds:
                    assignment[(e, d)] = off
        for d in DAYS:
            free = [e for e in emps if (e, d) not in assignment]
            slots = []
            for row in rows:
                used = sum(1 for e in emps if assignment.get((e, d)) == row)
                slots += [row] * (p.need(row, d, g) - used)
            rng.shuffle(free)
            for e, row in zip(free, slots):
                assignment[(e, d)] = row
    return assignment


def solve(p: Problem, seed: int = 0, time_limit: float = 20.0) -> Solution:
    """time_limit موجود عشان التوافق بس — التوزيع بياخد أجزاء من الثانية."""
    issues = errors(validate(p))
    if issues:
        raise ScheduleError(issues)
    t0 = time.perf_counter()
    kept, dropped = usable_requests(p)
    gender = {e.id: e.gender for e in p.employees}
    leave_names = {r.name for r in p.leave_rows}
    off = p.off_row.name if p.off_row and p.off_per_week else None
    fixed = {(r.employee_id, r.day): r.row for r in kept if r.row in leave_names}   # الإجازات المتطلبة
    if not _feasible(p, gender, fixed, off):
        raise ScheduleError([Issue(ERROR, "infeasible")])

    results, taken, off_days = [], {}, {}
    for req in sorted(p.requests, key=lambda r: r.order):
        if req.order in dropped:
            results.append(RequestResult(req, False, dropped[req.order]))
            continue
        if req.row in leave_names:
            results.append(RequestResult(req, True))
            continue
        g = gender[req.employee_id]
        key = (req.row, req.day, g)
        if p.need(*key) == 0:
            results.append(RequestResult(req, False, "not_needed", {"row": req.row, "day": req.day}))
            continue
        if taken.get(key, 0) >= p.need(*key):
            results.append(RequestResult(req, False, "full_by_earlier", {"row": req.row, "day": req.day}))
            continue
        if off and req.row == off and len(off_days.get(req.employee_id, [])) >= p.off_per_week:
            results.append(RequestResult(req, False, "off_taken", {"other": off_days[req.employee_id][0]}))
            continue
        trial = dict(fixed)
        trial[(req.employee_id, req.day)] = req.row
        if _feasible(p, gender, trial, off):
            fixed = trial
            taken[key] = taken.get(key, 0) + 1
            if off and req.row == off:
                off_days.setdefault(req.employee_id, []).append(req.day)
            results.append(RequestResult(req, True))
        else:
            results.append(RequestResult(req, False, "conflict"))

    assignment = _build(p, gender, fixed, off, random.Random(seed))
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
