import datetime
import re
from zoneinfo import ZoneInfo

_SCORE = re.compile(r"^\s*(\d{1,2})\s*[-:]\s*(\d{1,2})\s*$")


def parse_score(text: str) -> tuple[int, int]:
    """Parse a score like '2-1' or '3:0' into (ours, theirs)."""
    match = _SCORE.match(text)
    if not match:
        raise ValueError("Use a score like 2-1")
    return int(match.group(1)), int(match.group(2))


def parse_local_datetime(date: str, time: str, tz: ZoneInfo) -> datetime.datetime:
    """Turn 'YYYY-MM-DD' (or 'DD/MM') and 'HH:MM' in the team's timezone into an aware UTC datetime."""
    date = date.strip()
    time = time.strip()
    try:
        hour, minute = (int(part) for part in time.split(":"))
        if "/" in date:
            day, month = (int(part) for part in date.split("/")[:2])
            today = datetime.datetime.now(tz).date()
            year = today.year
            if datetime.date(year, month, day) < today:
                year += 1
            local_date = datetime.date(year, month, day)
        else:
            local_date = datetime.date.fromisoformat(date)
        local = datetime.datetime.combine(local_date, datetime.time(hour, minute), tzinfo=tz)
    except ValueError as error:
        raise ValueError("Use a date like 2026-12-24 or 24/12 and a time like 19:30") from error
    return local.astimezone(datetime.UTC)


def outcome(ours: int, theirs: int) -> str:
    if ours > theirs:
        return "W"
    if ours < theirs:
        return "L"
    return "D"


def record_line(results: list[tuple[int, int]]) -> str:
    """Summarise a list of (ours, theirs) scores as '3W 1L 0D'."""
    counts = {"W": 0, "L": 0, "D": 0}
    for ours, theirs in results:
        counts[outcome(ours, theirs)] += 1
    return f"{counts['W']}W {counts['L']}L {counts['D']}D"
