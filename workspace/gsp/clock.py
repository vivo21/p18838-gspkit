"""可注入时钟：环境变量 GSP_NOW 为 ISO8601 时间，未设置时取系统 UTC 时间。"""
import os
from datetime import datetime, timezone


def now():
    raw = os.environ.get("GSP_NOW")
    if raw:
        value = raw.strip()
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    return datetime.now(timezone.utc)


def today():
    return now().date()


def iso(value=None):
    value = value or now()
    return value.isoformat()
