"""Time calculations for the CLI alarm clock."""

from datetime import datetime, timedelta


def next_fire(text: str, now: datetime) -> datetime:
    """Return the next local datetime matching an ``HH:MM`` time.

    A time earlier than ``now`` is scheduled for tomorrow. An exact match
    remains scheduled for today.
    """
    try:
        hour_text, minute_text = text.split(":")
        if len(hour_text) != 2 or len(minute_text) != 2:
            raise ValueError
        hour, minute = int(hour_text), int(minute_text)
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError
    except (AttributeError, TypeError, ValueError):
        raise ValueError("time must be in HH:MM format") from None

    fire_at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if fire_at < now:
        fire_at += timedelta(days=1)
    return fire_at


def status(fire_at: datetime, now: datetime) -> str:
    """Return ``waiting``, ``due`` or ``missed`` for an alarm time."""
    if now < fire_at:
        return "waiting"
    if now - fire_at > timedelta(minutes=5):
        return "missed"
    return "due"


def snooze(now: datetime) -> datetime:
    """Return a fire time five minutes after ``now``."""
    return now + timedelta(minutes=5)
