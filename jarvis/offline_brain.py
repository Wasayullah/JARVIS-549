"""Offline fallback brain for JARVIS.

When Gemini or the internet is unavailable, this module answers stable,
knowledge-based questions from a small built-in FAQ and gives a useful,
honest fallback for everything else. It never invents live data (weather,
news, current events) -- those skills report that they are offline instead.

Replies are deliberately natural: they do not sprinkle the user's name into
every answer, and they never render a literal placeholder such as {name}.
"""

from __future__ import annotations

import random
import re

from config import profile

_RULES = [
    (
        r"\b(?:who are you|what are you|introduce yourself|tell me about yourself)\b",
        ["I'm JARVIS, your desktop AI assistant created by Mohammad Wasayullah."],
    ),
    (
        r"\b(?:who (?:created|made|built|developed) you|who'?s your creator|"
        r"your creator|who is your developer|who made jarvis)\b",
        ["I was created and developed by Mohammad Wasayullah."],
    ),
    (
        r"\b(?:what can you do|what do you do|your capabilities|list your features|"
        r"what features do you have|help me|help)\b",
        [
            "I can tell time/date, do maths, show system/battery info, take screenshots, "
            "open apps and websites, set timers, tell jokes, and chat when online. "
            "Type 'help' for the full list."
        ],
    ),
    (
        r"\b(?:how do you work|how were you built|what language|which language|"
        r"what are you built (?:with|in)|what technology|what are you written in)\b",
        [
            "My offline brain is written in Python with a small rule-based layer; "
            "when online, I use Gemini for free-form conversation."
        ],
    ),
    (
        r"\b(?:where are you|where do you (?:run|live|exist)|where do you stay)\b",
        ["I run locally on this computer as a desktop assistant."],
    ),
    (
        r"\b(?:are you (?:human|a person|alive)|are you a robot|are you ai|"
        r"are you an ai)\b",
        ["I'm an AI assistant, not a person -- but I'm always here to help."],
    ),
    (
        r"\b(?:how old are you|when were you (?:born|created)|your age)\b",
        ["I don't have an age like a person. I'm the JARVIS project created by Mohammad Wasayullah."],
    ),
    (
        r"\b(?:what is your purpose|why were you created|what is your goal)\b",
        ["My purpose is to be a helpful, private desktop assistant."],
    ),
    (
        r"\b(?:do you have internet|are you online|can you access the internet)\b",
        ["I'm in offline mode right now. My built-in commands still work."],
    ),
    (
        r"\b(?:what is ai|what is artificial intelligence)\b",
        ["AI is software that can learn patterns and generate answers or actions. Gemini is the online brain I use for that."],
    ),
    (
        r"\b(?:what is python)\b",
        ["Python is a general-purpose programming language I'm built with -- popular for automation, AI and data work."],
    ),
    (
        r"\b(?:capital of pakistan|pakistan'?s capital)\b",
        ["Islamabad is the capital of Pakistan."],
    ),
    (
        r"\b(?:largest city of pakistan|biggest city in pakistan)\b",
        ["Karachi is Pakistan's largest city."],
    ),
    (
        r"\b(?:national language of pakistan|language of pakistan)\b",
        ["Urdu is Pakistan's national language."],
    ),
    (
        r"\b(?:how many planets|planets in the solar system)\b",
        ["There are eight planets in our solar system."],
    ),
    (
        r"\b(?:largest planet|biggest planet)\b",
        ["Jupiter is the largest planet in our solar system."],
    ),
    (
        r"\b(?:speed of light)\b",
        ["About 299,792 kilometres per second in a vacuum."],
    ),
    (
        r"\b(?:boiling point of water)\b",
        ["100 degrees Celsius at sea level."],
    ),
    (
        r"\b(?:chemical symbol for gold|symbol for gold)\b",
        ["Au."],
    ),
]

_COMPILED = [(re.compile(pattern, re.IGNORECASE), replies) for pattern, replies in _RULES]

_OFFLINE_FALLBACK = (
    "I'm offline right now, so I can't look that up with Gemini. "
    "I can still help with time/date, maths, system info, screenshots, apps, "
    "websites, timers and jokes. Type 'help' to see everything I can do."
)

_UNREACHABLE_FALLBACK = (
    "I couldn't reach Gemini just now, so I answered from my offline "
    "brain. I can still do time/date, maths, system info, screenshots, apps and "
    "jokes -- type 'help' for the full list."
)


def answer(text: str, username: str = "", mode: str = "offline") -> str:
    """Return an offline answer for `text`.

    `username` is accepted for call-site compatibility but is intentionally
    not used to decorate every reply. mode="offline" means no API key is
    configured; mode="unreachable" means a key exists but the call failed.
    """
    question = " ".join((text or "").split())
    # The creator's digital profile is always known, even offline.
    known = profile.answer_question(question)
    if known:
        return known
    for pattern, replies in _COMPILED:
        if pattern.search(question):
            return random.choice(replies)
    return _UNREACHABLE_FALLBACK if mode == "unreachable" else _OFFLINE_FALLBACK
