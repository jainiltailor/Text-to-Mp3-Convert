"""Convert rows into MP3 files, one file per row and language."""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from text_to_mp3.reader import Row
from text_to_mp3.services import ServiceError

Translate = Callable[[str, str, str], str]  # text, source, target
Speak = Callable[[str, str, Path], None]  # text, language, path


class Status(Enum):
    CREATED = "created"
    SKIPPED = "skipped"
    FAILED = "failed"


@dataclass(frozen=True)
class Result:
    row: Row
    language: str
    status: Status
    detail: str  # file name, or the reason for a failure


class Converter:
    """Turns rows into audio.

    The translate and speak functions are passed in, so tests can replace
    the network with fakes.
    """

    def __init__(
        self,
        translate: Translate,
        speak: Speak,
        output: Path,
        source: str,
        targets: list[str],
        overwrite: bool = False,
    ) -> None:
        self._translate = translate
        self._speak = speak
        self._output = output
        self._source = source
        self._languages = list(dict.fromkeys([source, *targets]))  # no repeats
        self._overwrite = overwrite

    def convert(self, rows: list[Row]) -> Iterator[Result]:
        """Yield a result for each row and language as it finishes.

        A failure affects only its own file; the rest still run.
        """
        self._output.mkdir(parents=True, exist_ok=True)
        used: set[str] = set()
        for row in rows:
            for language in self._languages:
                yield self._convert_one(row, language, used)

    def _convert_one(self, row: Row, language: str, used: set[str]) -> Result:
        if not row.text:
            return Result(row, language, Status.FAILED, "the Information cell is empty")

        file_name = audio_file_name(row, language)
        key = file_name.casefold()  # Windows and macOS ignore case in names
        if key in used:
            return Result(row, language, Status.FAILED, f"another row already makes {file_name}")
        used.add(key)

        path = self._output / file_name
        if path.exists() and not self._overwrite:
            return Result(row, language, Status.SKIPPED, file_name)

        # Write to a temporary name first, so a run that dies halfway cannot
        # leave a broken MP3 that the next run would skip.
        partial = path.with_name(path.name + ".part")
        try:
            text = row.text
            if language != self._source:
                text = self._translate(text, self._source, language)
            self._speak(text, language, partial)
            partial.replace(path)
        except (ServiceError, OSError) as exc:
            return Result(row, language, Status.FAILED, str(exc))
        finally:
            partial.unlink(missing_ok=True)
        return Result(row, language, Status.CREATED, file_name)


def audio_file_name(row: Row, language: str) -> str:
    """Build a file name that is safe on every operating system."""
    parts = [_safe(part) for part in (row.number, row.name)]
    stem = "_".join(part for part in parts if part) or f"row{row.line}"
    return f"{stem}_{language}.mp3"


def _safe(text: str) -> str:
    # Drop only what file systems reject, so names in any script survive.
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", text)
    return re.sub(r"\s+", "-", cleaned).strip("-.")[:60]
