"""Regression tests for live time/date answers.

Run with:  python test_time_date.py
"""

from unittest.mock import patch

from jarvis import ai_engine, command, memory
from jarvis.skills import time_date


def test_intent_detection():
    for phrase in (
        "time", "what time is it", "tell me the real time", "current time",
        "live time", "global time", "world time", "time in Karachi",
        "time right now", "NO..search google for real time",
        "do you have the time", "what's the time", "what time zone is it",
    ):
        assert time_date.is_time_request(phrase), phrase

    for phrase in (
        "date", "what is the date", "today's date", "current date",
        "what day is it", "date in Karachi",
    ):
        assert time_date.is_date_request(phrase), phrase

    # Must not hijack coding requests, schedules or arbitrary sentences.
    for phrase in (
        "write a python script to print the time", "code a clock",
        "what time does the match start", "timer 30", "what is runtime",
        "tell me about Einstein",
    ):
        assert not time_date.is_time_request(phrase), phrase


def test_zone_extraction():
    assert time_date.extract_zone_key("time in Karachi") == "Asia/Karachi"
    assert time_date.extract_zone_key("current time in UTC") == "UTC"
    assert time_date.extract_zone_key("time in New York") == "America/New_York"
    assert time_date.extract_zone_key("time in Asia/Tokyo") == "Asia/Tokyo"
    assert time_date.extract_zone_key("what time is it") is None


def test_live_answers():
    answer = time_date.answer_time("tell me the real time")
    assert "The time is" in answer and "UTC" in answer
    assert any(ch.isdigit() for ch in answer)

    zoned = time_date.answer_time("time in Karachi")
    assert "Karachi" in zoned and "UTC+05:00" in zoned

    world = time_date.answer_time("global time")
    for label in ("UTC", "Karachi", "London", "Tokyo"):
        assert label in world

    assert "Today's date is" in time_date.answer_date("what is the date")


def test_router_never_calls_ai_for_time():
    for phrase in ("tell me the real time", "current time", "global time", "date"):
        with patch.object(ai_engine, "get_ai_response", side_effect=AssertionError("AI called")):
            reply = command.process_command(phrase, "mohammad")
        assert "do not have" not in reply.lower()
        assert "python" not in reply.lower()


def test_ai_engine_safety_net():
    with patch.object(ai_engine.requests, "post", side_effect=AssertionError("network called")):
        reply = ai_engine.get_ai_response("tell me the real time", "mohammad")
    assert "The time is" in reply


def test_prompt_contains_live_context():
    prompt = ai_engine.build_system_prompt("creator", "Mohammad")
    assert "Current local time:" in prompt and "Current UTC time:" in prompt
    assert "NEVER claim you lack access to real-time data" in prompt


def test_offline_answers_without_key():
    with patch.object(ai_engine.config, "GEMINI_API_KEY", ""):
        who = ai_engine.get_ai_response("who created you", "mohammad")
        fact = ai_engine.get_ai_response("capital of pakistan", "mohammad")
        unknown = ai_engine.get_ai_response("quantum chromodynamics explained", "mohammad")
    assert "Mohammad Wasayullah" in who
    assert "Islamabad" in fact
    assert "offline" in unknown.lower()
    assert "Gemini API key configured" not in unknown
    assert "{name}" not in unknown and "{username}" not in unknown
    assert not unknown.lower().startswith(("hello ", "hi ", "hey "))
    assert "Mohammad" not in unknown.split("\n")[0]  # no name prefix on every reply


def test_greetings_are_not_repeated():
    from jarvis import offline_brain

    prompt = ai_engine.build_system_prompt("user", "Mohammad")
    assert "Do NOT start every reply" in prompt
    assert "Always address the user by their own name" not in prompt

    for question in ("what is python", "capital of pakistan", "tell me a joke"):
        reply = offline_brain.answer(question, "mohammad")
        assert "{name}" not in reply
        assert not reply.lower().startswith(("hello ", "hi ", "hey "))

    assert ai_engine._strip_greeting("Hello Mohammad, Islamabad is the capital.") == (
        "Islamabad is the capital."
    )
    assert ai_engine._strip_greeting("Hello! How can I help?") == "Hello! How can I help?"


def test_offline_answers_when_network_fails():
    error = ai_engine.requests.exceptions.ConnectionError("no network")
    with (
        patch.object(ai_engine.config, "GEMINI_API_KEY", "dummy"),
        patch.object(ai_engine.requests, "post", side_effect=error),
    ):
        reply = ai_engine.get_ai_response("what is python", "mohammad")
    assert "Python is" in reply
    assert "Can't reach Gemini" not in reply


def test_network_skills_fail_gracefully():
    from jarvis.skills import weather, wikipedia_search

    error = weather.requests.exceptions.ConnectionError("offline")
    with patch.object(weather.requests, "get", side_effect=error):
        assert "internet connection" in weather.get_weather("Karachi")
    with patch.object(wikipedia_search.requests, "get", side_effect=error):
        assert "internet" in wikipedia_search.search_wikipedia("Einstein")


def test_401_error_is_actionable():
    from unittest.mock import Mock

    response = Mock(status_code=401, text="invalid key")
    response.json.return_value = {
        "error": {"details": [{"reason": "ACCESS_TOKEN_TYPE_UNSUPPORTED"}]}
    }
    with (
        patch.object(ai_engine.config, "GEMINI_API_KEY", "dummy"),
        patch.object(ai_engine.requests, "post", return_value=response),
    ):
        reply = ai_engine.get_ai_response("explain quantum computing", "mohammad")
    assert "HTTP 401" in reply
    assert "aistudio.google.com/apikey" in reply
    assert "ACCESS_TOKEN_TYPE_UNSUPPORTED" in reply


def test_poisoned_answers_are_rejected():
    bad = (
        "As I mentioned earlier, Mohammad, I do not have direct access to live web data...",
        "I cannot provide the current time directly...",
        "I am unable to perform live web searches...",
    )
    for answer in bad:
        assert memory._POISONED_AI_RE.search(answer)
    assert not memory._POISONED_AI_RE.search("The time is 08:00:00 PM (PKT, UTC+05:00).")


def test_creator_profile_is_known_offline():
    from config import profile

    with (
        patch.object(ai_engine.config, "GEMINI_API_KEY", ""),
        patch.object(ai_engine, "_cached_answer", return_value=""),
    ):
        creator = ai_engine.get_ai_response("who made you", "mohammad")
        links = ai_engine.get_ai_response("show me all my links", "mohammad")
        portfolio = ai_engine.get_ai_response("what is my portfolio link", "mohammad")
        generic = ai_engine.get_ai_response("what is github", "mohammad")
    assert "Mohammad Wasayullah" in creator
    assert "Significance" not in creator  # plain sentence, not a prompt label
    assert "wasayullah.vercel.app" in links and "wasay549.vercel.app" in links
    assert "github.com/Wasayullah" in links
    assert "wasayullah.vercel.app" in portfolio
    assert "github.com/Wasayullah" not in generic  # generic question not hijacked
    assert profile.find_link("open my linkedin")[0] == "linkedin"


def test_prompt_contains_creator_profile():
    prompt = ai_engine.build_system_prompt("creator", "Mohammad")
    assert "CREATOR PROFILE" in prompt
    assert "wasayullah.vercel.app" in prompt
    assert "github.com/Wasayullah" in prompt


def test_open_creator_link():
    with patch.object(command.webbrowser, "open") as opened:
        reply = command.process_command("open my portfolio", "mohammad")
    assert "Opening" in reply
    opened.assert_called_once_with("https://wasayullah.vercel.app")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("PASS", name)
