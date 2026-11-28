"""AI engine: rule-based quick replies + Google Gemini online fallback.

The rule-based layer answers common phrases instantly and offline. Anything
not covered falls through to the Gemini API (requires GEMINI_API_KEY env var).
"""

import random
import re
import requests

from config import config, profile
from jarvis import memory, offline_brain
from jarvis.skills import time_date

# One-time startup cleanup of stale "I have no live data" chat history.
memory.load_memory()


# ---------------------------------------------------------------------
# Rule-based quick replies
# ---------------------------------------------------------------------
def get_rule_response(user_input: str, rules: dict = None):
    """Return a canned reply for a matching phrase.

    Uses whole-phrase matching (word boundaries) so that, e.g., "hi" does
    not accidentally match the word "this" and "war" does not match "who
    are you". Only simple ASCII-phrase rules are eligible.
    """
    rules = rules if rules is not None else config.CHAT_RULES
    for key, options in rules.items():
        if not key.strip():
            continue
        words = key.split()
        # All words of the key must appear as whole words in the input.
        if all(re.search(r"\b" + re.escape(w) + r"\b", user_input) for w in words):
            return random.choice(options)
    return None


# ---------------------------------------------------------------------
# Gemini online brain
# ---------------------------------------------------------------------
SYSTEM_PROMPT_BASE = """
You are an advanced AI assistant created and developed by Mohammad Wasayullah.
Your name is "JARVIS". Never mention any underlying model provider.
Be concise, clear, and professional. Think step by step. When giving code,
include comments and best practices.
Never call the user by a different name. Use the user's name only when it feels
natural (for example, a greeting). Do NOT start every reply with "Hello",
"Hi", or the user's name -- just answer directly.

You are given the current local and UTC date/time in the live context below.
Use it directly. NEVER claim you lack access to real-time data, live web data,
a system clock or an internet feed. NEVER tell the user to run a Python script,
a terminal one-liner, or to check their own clock to find the time or date.
Answer time/date questions directly and confidently with the live context.
"""


def build_system_prompt(role: str, username: str = "") -> str:
    prompt = SYSTEM_PROMPT_BASE
    name = username.strip().title() if username and username.strip() else ""
    if role == "creator":
        prompt += (f"\nThe user is your creator, named {name or 'the user'}. "
                   "Be technical and direct, like a co-developer.\n")
    else:
        if name:
            prompt += (f"\nThe user's name is {name}. Be polite, simple, and helpful. "
                       "Don't repeat their name in every answer.\n")
        else:
            prompt += "\nThe user is a normal user. Be polite, simple, and helpful.\n"
    prompt += f"\nLIVE CONTEXT (always current, trust this): {time_date.live_context()}\n"
    # Give Gemini the creator's full, verified digital profile so it never
    # has to guess links, portfolio details or the creator's significance.
    prompt += "\n" + profile.profile_context() + "\n"
    return prompt


def is_available() -> bool:
    return bool(config.GEMINI_API_KEY)


# Old replies that falsely denied access to live time/data must never be
# replayed from memory -- they are stale and misleading.
_STALE_ANSWER_RE = re.compile(
    r"(?:do not have (?:direct )?access to (?:live|real)|"
    r"do not have access to real-time|unable to (?:perform live|provide the current time|access real-time)|"
    r"no live (?:web|internet)|cannot provide the current time|"
    r"python3?\s+-c\s+\"?import datetime)",
    re.IGNORECASE,
)

# Old cached replies that opened with "Hello <Name>," should not keep doing so.
_GREETING_PREFIX_RE = re.compile(
    r"^\s*(?:[Hh]ello|[Hh]i|[Hh]ey)[,]?\s+"
    r"(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)[,]\s*"
)


def _strip_greeting(text: str) -> str:
    cleaned = _GREETING_PREFIX_RE.sub("", text, count=1).strip()
    return cleaned or text


def _cached_answer(user_input: str, username: str) -> str:
    """Look up a previously stored Q&A from memory that matches the input,
    so we can answer instantly without hitting the network."""
    # Time and date answers are never cached: they must always be current.
    if time_date.is_time_request(user_input) or time_date.is_date_request(user_input):
        return ""
    try:
        user_profile = memory.get_user_profile(username)
    except Exception:
        return ""
    q = " ".join(user_input.lower().split())
    for turn in user_profile.get("history", []):
        stored_q = " ".join(str(turn.get("user", "")).lower().split())
        answer = str(turn.get("ai", ""))
        if stored_q and (stored_q == q or q in stored_q or stored_q in q):
            if _STALE_ANSWER_RE.search(answer):
                continue
            return _strip_greeting(answer)
    return ""


def _offline_response(
    user_input: str,
    username: str,
    mode: str = "offline",
    cached: str = "",
    note: str = "",
) -> str:
    """Answer without the network, optionally adding an explanation."""
    if cached:
        reply = cached + "\n\n(Answered from memory while offline.)"
    else:
        reply = offline_brain.answer(user_input, username, mode)
    if note:
        reply += "\n\n" + note
    return reply


def get_ai_response(user_input: str, username: str) -> str:
    # Safety net: time/date questions always come from the real local clock,
    # even if a caller reaches the AI engine directly.
    if time_date.is_time_request(user_input):
        return time_date.answer_time(user_input)
    if time_date.is_date_request(user_input):
        return time_date.answer_date(user_input)

    # Authoritative, offline-safe answers about the creator's digital presence.
    profile_answer = profile.answer_question(user_input)
    if profile_answer:
        return profile_answer

    cached = _cached_answer(user_input, username)
    if not config.GEMINI_API_KEY:
        return _offline_response(user_input, username, "offline", cached)

    try:
        user_profile = memory.get_user_profile(username)
        history = user_profile["history"][-config.GEMINI_HISTORY_TURNS:]
        role = user_profile["role"]
        system_prompt = build_system_prompt(role, username)

        contents = []
        for turn in history:
            contents.append({"role": "user", "parts": [{"text": turn["user"]}]})
            contents.append({"role": "model", "parts": [{"text": turn["ai"]}]})
        contents.append({"role": "user", "parts": [{"text": user_input}]})

        response = requests.post(
            config.GEMINI_URL,
            params={"key": config.GEMINI_API_KEY},
            json={
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
                "generationConfig": {"maxOutputTokens": config.GEMINI_MAX_OUTPUT_TOKENS},
            },
            # Fail fast if there is no connection, but allow a long read for
            # thinking-model replies once connected.
            timeout=config.GEMINI_TIMEOUT,
        )

        if response.status_code != 200:
            detail = (response.text or "no details").strip()[:300]
            if response.status_code in (401, 403):
                reason = ""
                try:
                    err = response.json().get("error", {})
                    reasons = err.get("details") or []
                    reason = reasons[0].get("reason", "") if reasons else err.get("status", "")
                except Exception:
                    pass
                hint = (
                    "The key is invalid, revoked, dormant, or was flagged as leaked "
                    "(keys committed to source code get blocked). Create a fresh key "
                    "at https://aistudio.google.com/apikey, set GEMINI_API_KEY in "
                    ".env, and restart me. Built-in commands still work without it."
                )
                if reason:
                    hint += f" [reason: {reason}]"
                note = f"Gemini rejected the API key (HTTP {response.status_code}). {hint}"
                return _offline_response(user_input, username, "offline", cached, note)
            if response.status_code == 400:
                note = ("Gemini couldn't accept my request (HTTP 400): "
                        f"{detail} Check the model name and request format.")
                return _offline_response(user_input, username, "offline", cached, note)
            if response.status_code == 429:
                return _offline_response(
                    user_input, username, "unreachable", cached,
                    "Gemini is rate-limiting me right now -- try again in a moment.",
                )
            return _offline_response(
                user_input, username, "unreachable", cached,
                f"Gemini error (HTTP {response.status_code}): {detail}",
            )

        try:
            data = response.json()
        except ValueError:
            return _offline_response(
                user_input, username, "unreachable", cached,
                "Gemini sent back a malformed response.",
            )

        candidates = data.get("candidates") or []
        if not candidates:
            feedback = data.get("promptFeedback", {})
            reason = feedback.get("blockReason", "no candidates returned")
            return _offline_response(
                user_input, username, "unreachable", cached,
                f"Gemini didn't return a reply ({reason}).",
            )

        parts = candidates[0].get("content", {}).get("parts", [])
        ai_reply = "".join(p.get("text", "") for p in parts).strip()
        if not ai_reply:
            return _offline_response(user_input, username, "unreachable", cached)

        memory.update_memory(username, user_input, ai_reply)
        return ai_reply

    except requests.exceptions.Timeout:
        return _offline_response(user_input, username, "unreachable", cached)
    except requests.exceptions.ConnectionError:
        return _offline_response(user_input, username, "unreachable", cached)
    except Exception:
        return _offline_response(
            user_input, username, "unreachable", cached,
            "Something went wrong reaching Gemini; I answered offline instead.",
        )
