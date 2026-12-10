import pytest
import requests

from text_to_mp3 import services
from text_to_mp3.services import ServiceError, with_retries


def failing(error, times):
    """Return an action that fails a number of times, then succeeds."""
    calls = []

    def action():
        calls.append(1)
        if len(calls) <= times:
            raise error
        return "ok"

    return action, calls


def test_temporary_error_is_retried():
    action, _ = failing(requests.ConnectionError("down"), times=2)
    waits = []
    assert with_retries(action, sleep=waits.append) == "ok"
    assert waits == [1, 2]


def test_gives_up_after_all_attempts():
    action, calls = failing(requests.ConnectionError("down"), times=99)
    with pytest.raises(ServiceError, match="after 3 attempts: could not reach Google"):
        with_retries(action, sleep=lambda _: None)
    assert len(calls) == 3


def test_permanent_error_is_not_retried():
    action, calls = failing(ValueError("bad text"), times=99)
    with pytest.raises(ServiceError, match="bad text"):
        with_retries(action)
    assert len(calls) == 1


def test_empty_translation_is_an_error(monkeypatch):
    class EmptyTranslator:
        def __init__(self, **kwargs):
            pass

        def translate(self, text):
            return None

    monkeypatch.setattr(services, "GoogleTranslator", EmptyTranslator)
    with pytest.raises(ServiceError, match="empty"):
        services.translate("x", "hi", "en")
