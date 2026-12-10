"""Talk to Google Translate and Google Text-to-Speech.

This is the only module that uses the network.
"""

import time
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

import requests
from deep_translator import GoogleTranslator
from deep_translator.exceptions import RequestError, TooManyRequests
from gtts import gTTS
from gtts.tts import gTTSError

T = TypeVar("T")

TIMEOUT_SECONDS = 30
TEMPORARY_ERRORS = (requests.RequestException, RequestError, TooManyRequests, gTTSError)


class ServiceError(Exception):
    """A translation or speech request failed."""


def with_retries(
    action: Callable[[], T],
    attempts: int = 3,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Run action, retrying temporary errors after 1, 2, 4... seconds."""
    for attempt in range(attempts):
        try:
            return action()
        except TEMPORARY_ERRORS as exc:
            if attempt == attempts - 1:
                raise ServiceError(f"failed after {attempts} attempts: {_reason(exc)}") from exc
            sleep(2**attempt)
        except Exception as exc:  # retrying will not help
            raise ServiceError(_reason(exc)) from exc
    raise ValueError("attempts must be at least 1")


def translate(text: str, source: str, target: str) -> str:
    result = with_retries(lambda: GoogleTranslator(source=source, target=target).translate(text))
    if not result:
        raise ServiceError("the translation came back empty")
    return result


def speak(text: str, language: str, path: Path) -> None:
    """Save text as an MP3 file."""
    with_retries(lambda: gTTS(text=text, lang=language, timeout=TIMEOUT_SECONDS).save(str(path)))


def _reason(exc: Exception) -> str:
    if isinstance(exc, requests.RequestException):
        return "could not reach Google"  # the full message includes a huge URL
    return str(exc) or type(exc).__name__
