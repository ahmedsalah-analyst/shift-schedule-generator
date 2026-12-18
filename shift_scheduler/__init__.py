"""مولّد جدول الورديات — توزيع الموظفين على الورديات من جدول المطلوب، مع طلبات الموظفين."""
from .model import DAYS, GENDERS, LEAVE, OFF, SHIFT, Employee, Problem, Request, Row, Solution
from .solve import ScheduleError, check, solve
from .validate import validate

__version__ = "1.0.0"
