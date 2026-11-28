"""Public digital profile of the creator -- JARVIS's knowledge base.

Everything here is sourced from Mohammad Wasayullah's public GitHub profile
(github.com/Wasayullah) and portfolio (wasayullah.vercel.app /
wasay549.vercel.app). Keep links here so they are easy to update and so
JARVIS can answer about them offline, without Gemini or the internet.
"""

from __future__ import annotations

import re

FULL_NAME = "Mohammad Wasayullah"
SHORT_NAME = "Wasay"
ROLE = "Full Stack Developer & Web/App Development Student"
LOCATION = "Karachi, Pakistan"

SUMMARY = (
    "Mohammad Wasayullah is a self-directed full-stack developer from Karachi, "
    "Pakistan, studying Web & App Development at SMIT (Saylani Mass IT Training, "
    "2025-26). His stack centres on JavaScript and Python, with React, Node.js, "
    "FastAPI, Firebase and MySQL; he is currently exploring AI, backend "
    "architecture, Linux internals and cybersecurity. He has 43 public GitHub "
    "repositories and a public portfolio of shipped, real-world projects."
)

PHILOSOPHY = "Learn it. Understand it. Build it yourself."

SIGNIFICANCE = (
    "His significance is in building and shipping projects he can fully explain, "
    "debug and extend himself rather than relying on generated code. His public "
    "work includes this desktop AI assistant (Jarvis-549), e-commerce, CRUD and "
    "auth apps, API integrations and game development -- all documented with "
    "live demos and source code."
)

# key -> label, URL, extra aliases
LINKS = {
    "portfolio": {
        "label": "Primary portfolio",
        "url": "https://wasayullah.vercel.app",
        "aliases": ["my site", "my website", "personal website", "wasayullah.vercel.app"],
    },
    "portfolio 2": {
        "label": "Second portfolio",
        "url": "https://wasay549.vercel.app",
        "aliases": ["wasay549", "wasay549 portfolio", "second portfolio", "other portfolio"],
    },
    "github": {
        "label": "GitHub",
        "url": "https://github.com/Wasayullah",
        "aliases": ["git", "my repos", "my repositories"],
    },
    "linkedin": {
        "label": "LinkedIn",
        "url": "https://www.linkedin.com/in/mohammad-wasay-ullah-a8805b3a7/",
        "aliases": ["my linked in"],
    },
    "instagram": {
        "label": "Instagram",
        "url": "https://www.instagram.com/wasayullah._.mohammad/",
        "aliases": ["insta"],
    },
    "facebook": {
        "label": "Facebook",
        "url": "https://www.facebook.com/profile.php?id=61579502534761",
        "aliases": ["fb"],
    },
    "x": {
        "label": "X / Twitter",
        "url": "https://x.com/WasayUllah369",
        "aliases": ["twitter", "tweet", "x.com"],
    },
    "stack overflow": {
        "label": "Stack Overflow",
        "url": "https://stackoverflow.com/users/33022748/mohammad-wasayullah",
        "aliases": ["stackoverflow", "stack overflow profile"],
    },
    "discord": {
        "label": "Discord server",
        "url": "https://discord.gg/Ff2v5vBss",
        "aliases": ["my discord server", "discord server"],
    },
    "email": {
        "label": "Email",
        "url": "wasayullahmohammad@gmail.com",
        "aliases": ["my gmail", "my mail", "contact email"],
    },
    "cv": {
        "label": "CV / Resume",
        "url": "https://flowcv.com/resume/sifp738b2vg3",
        "aliases": ["resume", "my cv", "download cv"],
    },
}

PROJECTS = [
    ("Vortex Kicks (e-commerce)", "https://vortex-kicks.vercel.app/", "https://github.com/Wasayullah"),
    ("Jarvis-549 (Python desktop AI assistant)", "https://github.com/Wasayullah/Jarvis-Final", "https://github.com/Wasayullah/Jarvis-Final"),
    ("Task Manager", "https://taskmgr-549.vercel.app/", "https://github.com/Wasayullah/Task-Manager"),
    ("Weather App", "https://weather-549.netlify.app/", "https://github.com/Wasayullah/Weather-app"),
    ("Firestore Firebase App", "https://firestore-549.vercel.app", "https://github.com/Wasayullah/Firestore-Firebase"),
    ("Firebase Authentication", "https://fireauth-549.netlify.app", "https://github.com/Wasayullah/Firebase-authentication"),
    ("Multi-User Auth (LocalStorage)", "https://auth-549.vercel.app/", "https://github.com/Wasayullah/Local-storage"),
    ("News App", "https://github.com/Wasayullah/News-app", "https://github.com/Wasayullah/News-app"),
    ("Coin Collection (Roblox/Lua)", "https://github.com/Wasayullah/Coin-Collection-in-Roblox", "https://github.com/Wasayullah/Coin-Collection-in-Roblox"),
    ("Salt'n Pepper clone (SCSS)", "https://github.com/Wasayullah/Clone-SnpMain", "https://github.com/Wasayullah/Clone-SnpMain"),
    ("AL-Mustafa Academy clone", "https://github.com/Wasayullah/AL-Mustafa-Academy", "https://github.com/Wasayullah/AL-Mustafa-Academy"),
]

SKILLS = [
    "JavaScript", "Python", "HTML5", "CSS3", "React", "Next.js", "Vite",
    "Tailwind CSS", "Bootstrap", "Node.js", "FastAPI", "Firebase", "MySQL",
    "Pandas", "NumPy", "Git", "GitHub", "Vercel", "Linux",
]

EDUCATION = (
    "Web & App Development, SMIT (Saylani Mass IT Training), 2025-26; "
    "Python for Data Science, Coursera, 2024."
)


def links_text() -> str:
    return "\n".join(f"{info['label']}: {info['url']}" for info in LINKS.values())


def projects_text() -> str:
    return "\n".join(f"- {name}: {live}" for name, live, _code in PROJECTS)


def profile_context() -> str:
    """Compact block injected into the AI system prompt."""
    return (
        f"CREATOR PROFILE: {SUMMARY}\n"
        f"Philosophy: {PHILOSOPHY}\n"
        f"Significance: {SIGNIFICANCE}\n"
        f"Education: {EDUCATION}\n"
        f"Skills: {', '.join(SKILLS)}.\n"
        f"Creator links (give these exact URLs when asked):\n{links_text()}\n"
        f"Featured projects:\n{projects_text()}"
    )


def _aliases() -> list[tuple[str, str]]:
    pairs = []
    for key, info in LINKS.items():
        for alias in [key] + info.get("aliases", []):
            pairs.append((alias.lower(), key))
    return sorted(pairs, key=lambda item: -len(item[0]))


_ALIASES = _aliases()


def find_link(query: str) -> tuple[str, dict] | None:
    """Find a named link in a question. Longest alias wins."""
    q = " " + " ".join((query or "").lower().split()) + " "
    for alias, key in _ALIASES:
        if re.search(r"\b" + re.escape(alias) + r"\b", q):
            return key, LINKS[key]
    return None


def answer_question(text: str) -> str | None:
    """Answer a question about the creator's digital presence, or None."""
    q = " ".join((text or "").lower().split())
    if not q:
        return None
    # Navigation is handled by the command router (it opens the URL).
    if re.match(r"^(?:open|launch|visit|go to|take me to)\b", q):
        return None

    if re.search(
        r"\b(?:social media|social links|my links|all (?:my )?links|"
        r"my profiles|all my accounts)\b",
        q,
    ):
        return "Here are all my public links:\n" + links_text()

    if re.search(
        r"\b(?:digital presence|online presence|where can i find me|"
        r"digital footprint)\b",
        q,
    ):
        return f"{SUMMARY}\n\n{SIGNIFICANCE}\n\nMy links:\n{links_text()}"

    if re.search(r"\b(?:portfolio|portfolios|my work|my projects)\b", q):
        return (
            "My portfolios:\n"
            f"- Primary: {LINKS['portfolio']['url']}\n"
            f"- Second: {LINKS['portfolio 2']['url']}\n\n"
            "Featured projects:\n" + projects_text()
        )

    if re.search(r"\b(?:my bio|my significance|my digital footprint|about me|tell me about me)\b", q):
        return f"{SUMMARY}\n{SIGNIFICANCE}\n\nMy links:\n{links_text()}"

    if re.search(
        r"\b(?:who is my creator|who is your creator|who (?:created|made|built|developed) you|"
        r"who'?s your creator|about your creator|tell me about your developer|"
        r"about my developer|your developer|about (?:my|your) creator)\b",
        q,
    ):
        return f"{SUMMARY}\n\n{SIGNIFICANCE}\n\nLinks:\n{links_text()}"

    match = find_link(q)
    # Only answer with a personal link when the question is about *our*
    # creator's presence ("my/your github"), not a generic "what is github".
    if (
        match
        and re.search(r"\b(?:my|your|wasay|creator'?s)\b", q)
        and re.search(r"\b(?:what|which|link|url|where|share|give|send)\b", q)
    ):
        key, info = match
        return f"My {info['label']}: {info['url']}"
    return None
