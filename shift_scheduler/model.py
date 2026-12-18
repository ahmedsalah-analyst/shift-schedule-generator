"""شكل البيانات: الفريق، والمطلوب، والطلبات، والنتيجة.

صفوف جدول المطلوب ليها 3 أنواع — والمستخدم هو اللي بيسمّيها (كل شركة ليها أسماءها):
  SHIFT  وردية شغل («8:00 - 3:00»، «Morning»…): العدد المطلوب بيتكتب لكل يوم ولكل نوع.
  OFF    الراحة الأسبوعية (صف واحد، «OFF»/«راحة»…): العدد بيتكتب لكل يوم، وكل موظف ياخد
         off_per_week يوم منها في الأسبوع.
  LEAVE  إجازة («AL»، «Sick»، «سنوي»…): العدد مش بيتكتب — بيتحسب من الطلبات، عشان محدش
         ياخد إجازة ماطلبهاش.
"""
from __future__ import annotations

from dataclasses import dataclass, field

DAYS = ("Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri")          # الأيام ثابتة؛ الورديات بس هي اللي بتتغير
DAY_NAMES = {"ar": ("السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة"),
             "en": ("Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday")}
GENDERS = ("M", "F")
SHIFT, OFF, LEAVE = "shift", "off", "leave"
KINDS = (SHIFT, OFF, LEAVE)


@dataclass
class Employee:
    id: str
    name: str
    gender: str                                  # "M" / "F"
    extra: dict = field(default_factory=dict)    # أعمدة تانية من الملف (TL، إيميل…) بتطلع زي ما هي


@dataclass
class Row:
    name: str
    kind: str = SHIFT


@dataclass
class Request:
    order: int                                   # الترتيب = الأولوية (اللي طلب الأول)
    employee_id: str
    day: str
    row: str
    note: str = ""


@dataclass
class Problem:
    employees: list
    rows: list
    required: dict                               # {(اسم الصف، اليوم، النوع): عدد} — للورديات والراحة بس
    requests: list = field(default_factory=list)
    off_per_week: int = 1

    # ── مساعدات ──
    def row(self, name):
        return next((r for r in self.rows if r.name == name), None)

    @property
    def shift_rows(self):
        return [r for r in self.rows if r.kind == SHIFT]

    @property
    def off_row(self):
        return next((r for r in self.rows if r.kind == OFF), None)

    @property
    def leave_rows(self):
        return [r for r in self.rows if r.kind == LEAVE]

    def count(self, gender):
        return sum(1 for e in self.employees if e.gender == gender)

    def employee(self, emp_id):
        return next((e for e in self.employees if e.id == emp_id), None)

    def need(self, row, day, gender) -> int:
        return int(self.required.get((row, day, gender), 0) or 0)


@dataclass
class RequestResult:
    request: Request
    granted: bool
    reason: str = ""                              # مفتاح السبب (i18n) لو الطلب متنفذش
    params: dict = field(default_factory=dict)


@dataclass
class Solution:
    assignment: dict                              # {(كود الموظف، اليوم): اسم الصف}
    requests: list                                # [RequestResult]
    seconds: float = 0.0

    def coverage(self, problem: Problem) -> dict:
        """{(الصف، اليوم، النوع): (المطلوب، الموجود)}"""
        got = {}
        genders = {e.id: e.gender for e in problem.employees}
        for (emp, day), row in self.assignment.items():
            key = (row, day, genders.get(emp))
            got[key] = got.get(key, 0) + 1
        out = {}
        for r in problem.rows:
            for d in DAYS:
                for g in GENDERS:
                    need = problem.need(r.name, d, g) if r.kind != LEAVE else got.get((r.name, d, g), 0)
                    out[(r.name, d, g)] = (need, got.get((r.name, d, g), 0))
        return out
