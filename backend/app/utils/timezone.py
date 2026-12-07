from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from app.config import Config

IST = ZoneInfo(Config.TIMEZONE)

def get_now_ist() -> datetime:
    """Returns the current timezone-aware datetime in IST."""
    return datetime.now(IST)

def parse_ist_deadline(date_str: str, time_str: str) -> datetime:
    """
    Parses date (YYYY-MM-DD) and time (HH:MM in 24h format) into timezone-aware IST datetime.
    """
    dt_str = f"{date_str.strip()} {time_str.strip()}"
    # Try 24h format first, then 12h formats if needed
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %I:%M %p", "%Y-%m-%d %I:%M%p"):
        try:
            naive_dt = datetime.strptime(dt_str, fmt)
            return naive_dt.replace(tzinfo=IST)
        except ValueError:
            continue
    raise ValueError(f"Invalid date or time format: '{date_str}' '{time_str}'. Expected YYYY-MM-DD and HH:MM.")

def is_deadline_passed(deadline_dt: datetime) -> bool:
    """
    Compares current IST time with deadline.
    Returns True if current time is >= deadline.
    """
    now = get_now_ist()
    if deadline_dt.tzinfo is None:
        # Treat as IST if naive
        deadline_dt = deadline_dt.replace(tzinfo=IST)
    else:
        deadline_dt = deadline_dt.astimezone(IST)
    return now >= deadline_dt

def format_ist_datetime(dt: datetime, fmt: str = "%d %b %Y, %I:%M %p IST") -> str:
    """Formats datetime in IST human-readable format."""
    if not dt:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    else:
        dt = dt.astimezone(IST)
    return dt.strftime(fmt)
