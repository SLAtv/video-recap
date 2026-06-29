import pytest
from recap.retry import call_with_retries


def test_returns_value_on_first_success():
    calls = []
    assert call_with_retries(lambda: calls.append(1) or "ok", sleep=lambda _: None) == "ok"
    assert len(calls) == 1


def test_retries_then_succeeds():
    state = {"n": 0}

    def flaky():
        state["n"] += 1
        if state["n"] < 3:
            raise ValueError("boom")
        return "ok"

    slept = []
    result = call_with_retries(flaky, attempts=3, base_delay=1.0, sleep=slept.append)
    assert result == "ok"
    assert state["n"] == 3
    assert slept == [1.0, 2.0]  # backoff exponencial


def test_reraises_last_error_after_exhausting():
    def always_fail():
        raise ValueError("nope")

    with pytest.raises(ValueError, match="nope"):
        call_with_retries(always_fail, attempts=2, sleep=lambda _: None)
