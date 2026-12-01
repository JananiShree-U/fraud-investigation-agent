"""Small helpers shared by the generator modules."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from .config import IST

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def inr(x: float) -> str:
    """Format rupees with Indian digit grouping: 1234567 -> ₹12,34,567."""
    n = int(round(x))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if n < 0 else "") + "₹" + s


def fmt_duration(td: timedelta) -> str:
    minutes = int(td.total_seconds() // 60)
    if minutes < 120:
        return f"{minutes} minutes"
    hours = minutes / 60
    if hours < 48:
        return f"{hours:.0f} hours"
    return f"{hours / 24:.1f} days"


def channel_for(amount: float, rng) -> str:
    """Pick a realistic Indian payment rail. RTGS needs ₹2 lakh+; UPI is usually capped near ₹1 lakh."""
    if amount >= 200_000:
        return rng.choice(["RTGS", "NEFT"])
    if amount <= 100_000:
        return rng.choice(["UPI", "IMPS", "IMPS", "NEFT"])
    return rng.choice(["IMPS", "NEFT"])


def month_starts(start: datetime, end: datetime) -> list[date]:
    """First day of every calendar month overlapping [start, end]."""
    d = date(start.year, start.month, 1)
    out = []
    while d <= end.date():
        out.append(d)
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return out


def days_between(start: datetime, end: datetime) -> list[date]:
    d, out = start.date(), []
    while d <= end.date():
        out.append(d)
        d += timedelta(days=1)
    return out


def at(d: date, hour: int, minute: int = 0) -> datetime:
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=IST)