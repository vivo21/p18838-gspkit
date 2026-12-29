"""gspkit v1 业务辅助函数（仅到期日计算）。"""
import calendar
from datetime import date, timedelta


def add_months(value: date, months: int) -> date:
    """按自然月推进，月末不足时取当月最后一天。"""
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def compute_expiry(issued_at: date, valid_months: int) -> date:
    """到期日 = 起始日 + 有效期月数 - 1 天（含起始日）。"""
    return add_months(issued_at, valid_months) - timedelta(days=1)
