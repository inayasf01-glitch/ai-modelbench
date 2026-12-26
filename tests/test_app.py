"""Offline tests: no API keys and no network needed."""
import providers
import reporting
from benchmarks import TASKS
from evaluator import extract_code, parse_judge, run_checks
from security import safe_csv_cell, safe_markdown, validate_prompt
from verify_locally import run_tests

TASK = {t.id: t for t in TASKS}
GOOD_CODE = '''```python
def is_prime(n):
    """Return True if n is prime."""
    return n > 1 and all(n % i for i in range(2, int(n ** 0.5) + 1))
```'''


def passed(task_id, text):
    return all(c["passed"] for c in run_checks(TASK[task_id], text))


def test_reasoning_answer():
    assert passed("R1", "Work...\nANSWER: 5")
    assert not passed("R1", "ANSWER: 10")
    assert not passed("R1", "It is five.")


def test_verdict_must_be_first_line():
    assert passed("S1", "**VERDICT: PHISHING**\nUrgent link.")
    assert not passed("S1", "VERDICT: LEGITIMATE")
    assert not passed("S1", "I think... VERDICT: PHISHING")


def test_code_static_checks():
    assert passed("C1", GOOD_CODE)
    assert not passed("C1", "```python\nimport os\ndef is_prime(n):\n    return True\n```")
    assert not passed("C1", "```python\ndef is_prime(n:\n```")


def test_local_unit_tests():
    assert run_tests(extract_code(GOOD_CODE), TASK["C1"])[:2] == (7, 7)
    assert run_tests("def is_prime(n):\n    return True", TASK["C1"])[0] == 3


def test_judge_parsing():
    good = ('```json\n{"accuracy": 80, "code_quality": null, "relevance": 90, '
            '"completeness": 70, "hallucination_flags": []}\n```')
    assert parse_judge(good)["average"] == 80.0
    assert parse_judge('{"accuracy": 500}') is None
    assert parse_judge("no json") is None


def test_security_helpers():
    assert validate_prompt("  ")
    assert validate_prompt("x" * 4001)
    assert "http" not in safe_markdown("![a](http://evil.example/x?d=1)")
    assert safe_csv_cell("=1+1") == "'=1+1"


def test_fallback_is_visible_and_keys_hidden(monkeypatch):
    def fake(model, prompt, system, api_key):
        if model == "gemini-3.8-flash":
            raise providers.ProviderError(f"429 quota for {api_key}", 429)
        return "ANSWER: 5", model

    monkeypatch.setattr(providers, "_call_gemini", fake)
    result = providers.call_model("Gemini", "gemini-3.8-flash", "p", "s", {"Gemini": "SECRET"})
    assert result.ok and result.fallback_used
    assert result.actual_model == "gemini-3.5-flash-lite"
    assert "SECRET" not in result.attempts[0]


def test_bad_key_stops_immediately(monkeypatch):
    def fake(*args):
        raise providers.ProviderError("401 bad key", 401)

    monkeypatch.setattr(providers, "_call_openrouter", fake)
    result = providers.call_model("OpenRouter", "x:free", "p", "s", {"OpenRouter": "k"})
    assert not result.ok and len(result.attempts) == 1


def test_recommendation_needs_paired_results():
    assert "No paired" in reporting.recommendation([])
