"""Live time and date skills.

These answers come from the local clock (and the optional IANA timezone
database), never from an LLM. Any phrasing of "what time is it", "real /
current / live time", "time in Karachi", "world time", etc. is answered here
so the AI fallback can never claim it lacks real-time data.
"""

from __future__ import annotations

import datetime
import re
from zoneinfo import ZoneInfo

try:  # Windows users need `tzdata` (listed in requirements.txt)
    from zoneinfo import ZoneInfoNotFoundError
except ImportError:  # pragma: no cover - Python 3.9+ always provides this
    ZoneInfoNotFoundError = Exception


# Friendly location / abbreviation -> IANA timezone key.
ZONE_ALIASES = {
    "utc": "UTC",
    "gmt": "UTC",
    "zulu": "UTC",
    "coordinated universal time": "UTC",
    "karachi": "Asia/Karachi",
    "pkt": "Asia/Karachi",
    "pakistan": "Asia/Karachi",
    "islamabad": "Asia/Karachi",
    "lahore": "Asia/Karachi",
    "london": "Europe/London",
    "uk": "Europe/London",
    "england": "Europe/London",
    "new york": "America/New_York",
    "nyc": "America/New_York",
    "ny": "America/New_York",
    "los angeles": "America/Los_Angeles",
    "la": "America/Los_Angeles",
    "chicago": "America/Chicago",
    "toronto": "America/Toronto",
    "dubai": "Asia/Dubai",
    "uae": "Asia/Dubai",
    "abu dhabi": "Asia/Dubai",
    "india": "Asia/Kolkata",
    "delhi": "Asia/Kolkata",
    "mumbai": "Asia/Kolkata",
    "kolkata": "Asia/Kolkata",
    "dhaka": "Asia/Dhaka",
    "bangladesh": "Asia/Dhaka",
    "colombo": "Asia/Colombo",
    "kabul": "Asia/Kabul",
    "tehran": "Asia/Tehran",
    "cairo": "Africa/Cairo",
    "egypt": "Africa/Cairo",
    "riyadh": "Asia/Riyadh",
    "jeddah": "Asia/Riyadh",
    "saudi arabia": "Asia/Riyadh",
    "istanbul": "Europe/Istanbul",
    "turkey": "Europe/Istanbul",
    "paris": "Europe/Paris",
    "berlin": "Europe/Berlin",
    "moscow": "Europe/Moscow",
    "singapore": "Asia/Singapore",
    "bangkok": "Asia/Bangkok",
    "beijing": "Asia/Shanghai",
    "shanghai": "Asia/Shanghai",
    "china": "Asia/Shanghai",
    "hong kong": "Asia/Hong_Kong",
    "tokyo": "Asia/Tokyo",
    "japan": "Asia/Tokyo",
    "seoul": "Asia/Seoul",
    "sydney": "Australia/Sydney",
    "melbourne": "Australia/Melbourne",
    "auckland": "Pacific/Auckland",
    "sao paulo": "America/Sao_Paulo",
    "brazil": "America/Sao_Paulo",
}

ZONE_LABELS = {
    "UTC": "UTC",
    "Asia/Karachi": "Karachi (PKT)",
    "Europe/London": "London",
    "America/New_York": "New York",
    "America/Los_Angeles": "Los Angeles",
    "America/Chicago": "Chicago",
    "America/Toronto": "Toronto",
    "Asia/Dubai": "Dubai",
    "Asia/Kolkata": "India (IST)",
    "Asia/Dhaka": "Dhaka",
    "Asia/Colombo": "Colombo",
    "Asia/Kabul": "Kabul",
    "Asia/Tehran": "Tehran",
    "Africa/Cairo": "Cairo",
    "Asia/Riyadh": "Riyadh",
    "Europe/Istanbul": "Istanbul",
    "Europe/Paris": "Paris",
    "Europe/Berlin": "Berlin",
    "Europe/Moscow": "Moscow",
    "Asia/Singapore": "Singapore",
    "Asia/Bangkok": "Bangkok",
    "Asia/Shanghai": "Beijing / Shanghai",
    "Asia/Hong_Kong": "Hong Kong",
    "Asia/Tokyo": "Tokyo",
    "Asia/Seoul": "Seoul",
    "Australia/Sydney": "Sydney",
    "Australia/Melbourne": "Melbourne",
    "Pacific/Auckland": "Auckland",
    "America/Sao_Paulo": "Sao Paulo",
}

# Last-resort offsets if the timezone database is not installed. `tzdata`
# in requirements.txt is the proper fix; this keeps answers useful anyway.
_FIXED_OFFSET_MINUTES = {
    "UTC": 0,
    "Asia/Karachi": 300,
    "Asia/Dubai": 240,
    "Asia/Kolkata": 330,
    "Asia/Dhaka": 360,
    "Asia/Tokyo": 540,
    "Asia/Shanghai": 480,
    "Asia/Singapore": 480,
    "Europe/London": 0,
    "Europe/Paris": 60,
    "Europe/Berlin": 60,
    "Europe/Moscow": 180,
    "America/New_York": -300,
    "America/Chicago": -360,
    "America/Los_Angeles": -480,
    "America/Toronto": -300,
    "America/Sao_Paulo": -180,
    "Australia/Sydney": 600,
    "Australia/Melbourne": 600,
    "Pacific/Auckland": 720,
}

# Requests for *code about* time must stay with the AI, not this skill.
_CODING_RE = re.compile(
    r"\b(?:code|script|program|function|snippet|algorithm|compile|write|implement|"
    r"python|javascript|typescript|java|c\+\+|html|css|sql|bash|powershell|"
    r"module|terminal|command line)\b",
    re.IGNORECASE,
)

_TIME_PATTERNS = [
    r"^time\b",
    r"\b(?:what|what's|whats|which)\s+(?:is\s+)?(?:the\s+)?(?:current|live|real|local|global|world|exact)?\s*time\b",
    r"\b(?:tell|give|show|check|know|have)\s+(?:me\s+)?(?:the\s+)?(?:current|live|real|local|global|world|exact)?\s*time\b",
    r"\b(?:current|live|real|local|global|world|exact|system)\s+time\b",
    r"\btime\s+(?:right\s+)?now\b",
    r"\btime\s+in\s+\w+",
    r"\b(?:what|which)\s+time\s+(?:is\s+it|zone|do\s+you\s+have)\b",
    r"\bdo\s+you\s+(?:have|know)\s+the\s+time\b",
]
_DATE_PATTERNS = [
    r"^date\b",
    r"\b(?:what|what's|whats|which)\s+(?:is\s+)?(?:the\s+)?(?:current|today'?s)?\s*date\b",
    r"\b(?:tell|give|show|check)\s+(?:me\s+)?(?:the\s+)?(?:current|today'?s)?\s*date\b",
    r"\b(?:current|today'?s)\s+date\b",
    r"\bdate\s+(?:today|right\s+now)\b",
    r"\b(?:what|which)\s+day\s+is\s+it\b",
]
_GLOBAL_RE = re.compile(
    r"\b(?:global|world(?:wide)?|around the world|international|"
    r"all (?:the )?time ?zones|different time zones)\b",
    re.IGNORECASE,
)
_PREPOSITION_RE = re.compile(
    r"\b(?:in|at|for|of|zone|timezone)\s+(?:the\s+)?$", re.IGNORECASE
)

_TIME_RE = [re.compile(p, re.IGNORECASE) for p in _TIME_PATTERNS]
_DATE_RE = [re.compile(p, re.IGNORECASE) for p in _DATE_PATTERNS]

# "What time does the match start?" asks for a schedule, not the clock.
_NOT_CLOCK_RE = re.compile(
    r"\b(?:timer|start|starts|begin|begins|open|opens|close|closes|end|ends|"
    r"schedule|scheduled|appointment|meeting|alarm|deadline|flight|train|"
    r"bus|match|game|movie|class|shift|works?)\b",
    re.IGNORECASE,
)


def is_coding_request(text: str) -> bool:
    """True when the user wants code about time, not the time itself."""
    return bool(_CODING_RE.search(text or ""))


def is_time_request(text: str) -> bool:
    t = " ".join((text or "").lower().split())
    if not t or is_coding_request(t) or _NOT_CLOCK_RE.search(t):
        return False
    return any(pattern.search(t) for pattern in _TIME_RE)


def is_date_request(text: str) -> bool:
    t = " ".join((text or "").lower().split())
    if not t or is_coding_request(t) or _NOT_CLOCK_RE.search(t):
        return False
    return any(pattern.search(t) for pattern in _DATE_RE)


def is_global_time_request(text: str) -> bool:
    return is_time_request(text) and bool(_GLOBAL_RE.search(text or ""))


def extract_zone_key(query: str) -> str | None:
    """Return the IANA key named in the query, or None for local time."""
    text = " " + " ".join((query or "").lower().split()) + " "
    best = None  # (score, key); score = (follows_preposition, words, -position)
    for alias, key in ZONE_ALIASES.items():
        for match in re.finditer(r"\b" + re.escape(alias) + r"\b", text):
            prefix = text[max(0, match.start() - 18):match.start()]
            score = (
                1 if _PREPOSITION_RE.search(prefix) else 0,
                len(alias.split()),
                -match.start(),
            )
            if best is None or score > best[0]:
                best = (score, key)
    if best:
        return best[1]
    # Direct IANA key, e.g. "Asia/Karachi" or "US/Eastern".
    direct = re.search(r"\b[A-Za-z]+/[A-Za-z_]+\b", query or "")
    if direct and _make_timezone(direct.group(0)) is not None:
        return direct.group(0)
    return None


def _make_timezone(key: str):
    try:
        return ZoneInfo(key)
    except (ZoneInfoNotFoundError, ValueError, KeyError, OSError):
        minutes = _FIXED_OFFSET_MINUTES.get(key)
        if minutes is None:
            return None
        return datetime.timezone(datetime.timedelta(minutes=minutes))


def _local_now() -> datetime.datetime:
    return datetime.datetime.now().astimezone()


def _zone_now(key: str | None = None) -> datetime.datetime | None:
    if not key:
        return _local_now()
    tz = _make_timezone(key)
    if tz is None:
        return None
    return datetime.datetime.now(tz)


def _offset_text(dt: datetime.datetime) -> str:
    offset = dt.utcoffset()
    if offset is None:
        return ""
    total = int(offset.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    return f"UTC{sign}{total // 3600:02d}:{(total % 3600) // 60:02d}"


def live_context() -> str:
    """Real, current time context injected into the AI system prompt."""
    local = _local_now()
    utc = datetime.datetime.now(datetime.timezone.utc)
    return (
        f"Current local time: {local:%A, %B %d, %Y at %I:%M:%S %p} "
        f"({_offset_text(local)}). "
        f"Current UTC time: {utc:%A, %B %d, %Y at %H:%M:%S} UTC."
    )


def get_time(zone_key: str | None = None) -> str:
    now = _zone_now(zone_key)
    if now is None:
        local = _local_now()
        return (
            f"I don't have timezone data for '{zone_key}'. "
            f"Your local time is {local:%I:%M:%S %p} ({_offset_text(local)})."
        )
    if zone_key:
        label = ZONE_LABELS.get(zone_key, zone_key)
        return f"The time in {label} is {now:%I:%M:%S %p} ({_offset_text(now)})."
    label = now.tzname() or "Local time"
    return f"The time is {now:%I:%M:%S %p} ({label}, {_offset_text(now)})."


def get_date(zone_key: str | None = None) -> str:
    now = _zone_now(zone_key)
    if now is None:
        return f"I don't have timezone data for '{zone_key}'. Today's date is {_local_now():%A, %B %d, %Y}."
    if zone_key:
        label = ZONE_LABELS.get(zone_key, zone_key)
        return f"The date in {label} is {now:%A, %B %d, %Y}."
    return f"Today's date is {now:%A, %B %d, %Y}."


def get_date_and_time(zone_key: str | None = None) -> str:
    return f"{get_time(zone_key)} {get_date(zone_key)}"


def get_world_time() -> str:
    rows = []
    local = _local_now()
    rows.append(f"Local time - {local:%I:%M %p} ({_offset_text(local)})")
    for key in (
        "UTC", "Asia/Karachi", "Europe/London", "Asia/Dubai",
        "Asia/Kolkata", "America/New_York", "Asia/Tokyo",
    ):
        now = _zone_now(key)
        if now is not None:
            rows.append(f"{ZONE_LABELS.get(key, key)} - {now:%I:%M %p} ({_offset_text(now)})")
    return "Current time around the world:\n" + "\n".join(rows)


def answer_time(query: str) -> str:
    """Full answer for any time question, whether local, zoned or global."""
    if is_global_time_request(query):
        return get_world_time()
    return get_time(extract_zone_key(query))


def answer_date(query: str) -> str:
    return get_date(extract_zone_key(query))


def get_greeting() -> str:
    hour = _local_now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"
