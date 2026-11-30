"""RFC 3339 UTC timestamp helpers shared by the bridge."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(value: datetime | None = None) -> str:
    """Render a datetime as e.g. ``2026-11-30T12:00:00Z``."""
    current = value or utcnow()
    return current.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse(value: str | None) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def is_expired(value: str | None) -> bool:
    parsed = parse(value)
    return parsed is not None and parsed <= utcnow()


def in_seconds(seconds: int) -> str:
    return iso(utcnow() + timedelta(seconds=seconds))
