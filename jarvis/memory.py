"""Memory / user-profile persistence backed by a JSON store.

Each user gets a profile keyed by their lowercased name, containing a
bounded chat history and a role ("creator" vs "user") that tunes the
assistant's tone.
"""

import json
import os
import re

from config import config


# Old replies that denied live time/data access poison the chat history and
# make the AI repeat them ("as I mentioned earlier..."). Drop them on load.
_POISONED_AI_RE = re.compile(
    r"(?:unable to (?:perform live|provide the current time|access real-time)|"
    r"do not have (?:direct )?access to (?:live|real-time|real)|"
    r"cannot provide the current time|"
    r"don't use external searches|"
    r"here is (?:a|the) (?:robust )?python script to fetch)",
    re.IGNORECASE,
)


def normalize_name(name: str) -> str:
    return name.strip().lower()


def load_memory() -> dict:
    if os.path.exists(config.MEMORY_FILE):
        try:
            with open(config.MEMORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return {}
        changed = False
        for profile in data.values():
            if not isinstance(profile, dict):
                continue
            history = profile.get("history", [])
            if not isinstance(history, list):
                continue
            cleaned = [
                turn for turn in history
                if not _POISONED_AI_RE.search(str(turn.get("ai", "")))
            ]
            if len(cleaned) != len(history):
                profile["history"] = cleaned
                changed = True
        if changed:
            save_memory(data)
        return data
    return {}


def save_memory(memory: dict):
    try:
        with open(config.MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print("MEMORY SAVE ERROR:", e)


def get_user_profile(username: str) -> dict:
    memory = load_memory()
    if username not in memory:
        memory[username] = {
            "history": [],
            "role": "creator" if "mohammad" in username else "user",
        }
        save_memory(memory)
    return memory[username]


def update_memory(username: str, user_input: str, ai_response: str):
    if _POISONED_AI_RE.search(str(ai_response)):
        return  # never persist misleading "no live data" replies again
    memory = load_memory()
    if username not in memory:
        memory[username] = {"history": [], "role": "user"}
    memory[username]["history"].append({"user": user_input, "ai": ai_response})
    memory[username]["history"] = memory[username]["history"][-20:]
    save_memory(memory)
