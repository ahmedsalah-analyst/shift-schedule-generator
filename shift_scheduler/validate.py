"""التحقق قبل التوزيع: الأرقام لازم تبقى مظبوطة بالظبط — مفيش «زيادة» ولا «ناقص».

لكل يوم ولكل نوع:  عدد الموظفين = الورديات + الراحة + طلبات الإجازة في اليوم ده.
وفي الأسبوع:      أماكن الراحة لكل نوع = عدد الموظفين × أيام الراحة في الأسبوع.
والطلبات: الموظف موجود، واليوم مفهوم، والصف في الجدول، ومفيش طلبين لنفس الموظف في نفس اليوم.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import DAYS, GENDERS, LEAVE, OFF, Problem, Request

ERROR, WARNING = "error", "warning"


@dataclass
class Issue:
    level: str
    code: str
    params: dict = field(default_factory=dict)


def usable_requests(p: Problem):
    """(الطلبات السليمة بالترتيب، {order: سبب الاستبعاد})."""
    known = {e.id for e in p.employees}
    rows = {r.name for r in p.rows}
    kept, dropped, seen = [], {}, {}
    for req in sorted(p.requests, key=lambda r: r.order):
        if req.employee_id not in known or req.day not in DAYS or req.row not in rows:
            dropped[req.order] = "invalid"
            continue
        key = (req.employee_id, req.day)
        if key in seen:
            dropped[req.order] = "duplicate"
            continue
        seen[key] = req.order
        kept.append(req)
    return kept, dropped


def leave_counts(p: Problem) -> dict:
    """{(اليوم، النوع): عدد طلبات الإجازة} — صفوف الإجازة بتتحسب من الطلبات."""
    genders = {e.id: e.gender for e in p.employees}
    leaves = {r.name for r in p.leave_rows}
    counts = {}
    for req in usable_requests(p)[0]:
        if req.row in leaves:
            key = (req.day, genders[req.employee_id])
            counts[key] = counts.get(key, 0) + 1
    return counts


def day_balance(p: Problem) -> dict:
    """{(اليوم، النوع): الموظفين − (الورديات + الراحة + الإجازات)} — لازم كله يبقى 0."""
    leaves = leave_counts(p)
    out = {}
    for d in DAYS:
        for g in GENDERS:
            planned = sum(p.need(r.name, d, g) for r in p.rows if r.kind != LEAVE) + leaves.get((d, g), 0)
            out[(d, g)] = p.count(g) - planned
    return out


def validate(p: Problem) -> list:
    issues = []
    if not p.employees:
        issues.append(Issue(ERROR, "no_employees"))
    seen = set()
    for e in p.employees:
        if e.gender not in GENDERS:
            issues.append(Issue(ERROR, "bad_gender", {"emp": e.id, "value": e.gender}))
        if e.id in seen:
            issues.append(Issue(ERROR, "dup_employee", {"emp": e.id}))
        seen.add(e.id)
    if not p.shift_rows:
        issues.append(Issue(ERROR, "no_shift_rows"))
    offs = [r.name for r in p.rows if r.kind == OFF]
    if p.off_per_week and not offs:
        issues.append(Issue(ERROR, "no_off_row"))
    if len(offs) > 1:
        issues.append(Issue(ERROR, "many_off_rows", {"rows": "، ".join(offs)}))

    known = {e.id for e in p.employees}
    rows = {r.name for r in p.rows}
    first = {}
    for req in sorted(p.requests, key=lambda r: r.order):
        if req.employee_id not in known:
            issues.append(Issue(WARNING, "req_unknown_employee", {"order": req.order, "emp": req.employee_id}))
        elif req.day not in DAYS:
            issues.append(Issue(WARNING, "req_unknown_day", {"order": req.order, "day": req.day}))
        elif req.row not in rows:
            issues.append(Issue(WARNING, "req_unknown_row", {"order": req.order, "row": req.row}))
        else:
            key = (req.employee_id, req.day)
            if key in first:
                issues.append(Issue(WARNING, "req_duplicate", {"order": req.order, "first": first[key]}))
            else:
                first[key] = req.order

    if any(i.level == ERROR for i in issues):
        return issues
    for (d, g), diff in day_balance(p).items():
        if diff:
            need = p.count(g) - diff
            issues.append(Issue(ERROR, "day_unbalanced", {"day": d, "gender": g, "have": p.count(g), "need": need,
                                                          "diff": f"{diff:+d}"}))
    off = p.off_row
    if off and p.off_per_week:
        for g in GENDERS:
            have = sum(p.need(off.name, d, g) for d in DAYS)
            need = p.count(g) * p.off_per_week
            if have != need:
                issues.append(Issue(ERROR, "off_week_unbalanced", {"gender": g, "have": have, "need": need}))
    return issues


def errors(issues) -> list:
    return [i for i in issues if i.level == ERROR]


def ready(p: Problem) -> bool:
    return not errors(validate(p))


__all__ = ["Issue", "ERROR", "WARNING", "validate", "errors", "ready", "day_balance", "leave_counts",
           "usable_requests", "Request"]
