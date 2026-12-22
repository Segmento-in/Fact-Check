"""Public deployment guard: CORS-origin check and in-memory daily caps."""
from datetime import datetime, timedelta, timezone
import math
import threading
from typing import Callable, Literal

from fastapi import Request

from app.config import Settings

PUBLIC_VISITOR_DAILY_CHECKS = 3
PUBLIC_VISITOR_DAILY_EXTRACTS = 6
PUBLIC_VISITOR_TABLE_MAX = 5_000

ORIGIN_NOT_ALLOWED_MESSAGE = "This request is not allowed from this website."
DAILY_LIMIT_MESSAGE = "The free daily limit is used up. Please try again tomorrow."
VISITOR_LIMIT_MESSAGE = "You have used your free checks for today. Please try again tomorrow."

_lock = threading.Lock()
_clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
_state: dict = {
    "day": None,
    "global": {"extract": 0, "check": 0},
    "visitors": {},
}


def reset_public_guard(*, clock: Callable[[], datetime] | None = None) -> None:
    """Reset in-memory public counters and optionally inject a UTC clock for tests."""
    global _clock
    with _lock:
        _clock = clock or (lambda: datetime.now(timezone.utc))
        _state["day"] = None
        _state["global"] = {"extract": 0, "check": 0}
        _state["visitors"].clear()


def _ensure_current_day(now: datetime) -> None:
    today = now.date()
    if _state["day"] != today:
        _state["day"] = today
        _state["global"] = {"extract": 0, "check": 0}
        _state["visitors"].clear()


def _seconds_to_next_utc_midnight(now: datetime) -> int:
    next_midnight = datetime(now.year, now.month, now.day, tzinfo=timezone.utc) + timedelta(days=1)
    return max(1, math.ceil((next_midnight - now).total_seconds()))


def _visitor_key(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        first = xff.split(",", 1)[0].strip()
        if first:
            return first
    if request.client and request.client.host:
        return request.client.host.strip()
    return ""


def origin_allowed(request: Request, config: Settings) -> bool:
    """Return True when Origin matches an explicit entry in config.CORS_ORIGINS."""
    # ponytail: a script can fake the Origin header, so the daily caps are the real protection; trigger: move to signed tokens or user accounts before raising public caps or opening non-browser clients.
    origin = request.headers.get("origin")
    if not origin or origin == "*":
        return False
    allowed = {entry for entry in config.CORS_ORIGINS if entry and entry != "*"}
    return origin in allowed


def consume_public_quota(
    kind: Literal["extract", "check"],
    request: Request,
    config: Settings,
) -> tuple[str, str, int] | None:
    """Check and consume one public daily quota unit; return failure tuple or None."""
    # ponytail: in-memory counters reset when the server restarts and the first X-Forwarded-For entry can be forged, so the global cap is the hard guard; trigger: credits used up unexpectedly, or abuse seen in counts, then move counters to Appwrite or add accounts.
    with _lock:
        now = _clock().astimezone(timezone.utc)
        _ensure_current_day(now)
        retry_after = _seconds_to_next_utc_midnight(now)

        global_limit = config.PUBLIC_DAILY_EXTRACTS if kind == "extract" else config.PUBLIC_DAILY_CHECKS
        visitor_limit = PUBLIC_VISITOR_DAILY_EXTRACTS if kind == "extract" else PUBLIC_VISITOR_DAILY_CHECKS

        if _state["global"][kind] >= global_limit:
            return ("daily_limit_reached", DAILY_LIMIT_MESSAGE, retry_after)

        key = _visitor_key(request)
        if not key:
            return ("visitor_limit_reached", VISITOR_LIMIT_MESSAGE, retry_after)

        visitors = _state["visitors"]
        if key not in visitors and len(visitors) >= PUBLIC_VISITOR_TABLE_MAX:
            return ("visitor_limit_reached", VISITOR_LIMIT_MESSAGE, retry_after)

        entry = visitors.setdefault(key, {"extract": 0, "check": 0})
        if entry[kind] >= visitor_limit:
            return ("visitor_limit_reached", VISITOR_LIMIT_MESSAGE, retry_after)

        _state["global"][kind] += 1
        entry[kind] += 1
        return None

