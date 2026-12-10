"""Command-line interface."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from gtts.lang import tts_langs

from text_to_mp3 import services
from text_to_mp3.converter import Converter, Speak, Status, Translate
from text_to_mp3.reader import InputError, read_rows

EXIT_OK = 0
EXIT_FAILURES = 1  # some files could not be made
EXIT_USAGE = 2  # bad options or input file (argparse uses 2 as well)


def main(
    argv: list[str] | None = None,
    translate: Translate = services.translate,
    speak: Speak = services.speak,
) -> int:
    # Do not crash on consoles that cannot show Hindi or other scripts.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")

    args = _parse_args(argv)

    try:
        rows = read_rows(args.input)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if not rows:
        print("error: the file has no data rows", file=sys.stderr)
        return EXIT_USAGE

    converter = Converter(translate, speak, args.output, args.source, args.target, args.overwrite)
    totals: Counter[Status] = Counter()
    try:
        for result in converter.convert(rows):
            totals[result.status] += 1
            if result.status is Status.FAILED:
                print(
                    f"failed   row {result.row.line} ({result.language}): {result.detail}",
                    file=sys.stderr,
                )
            else:
                print(f"{result.status.value:<8} {result.detail}")
    except OSError as exc:
        print(f"error: cannot write to {args.output}: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except KeyboardInterrupt:
        print("\nStopped. Run the same command again to continue.", file=sys.stderr)
        return 130

    print("Done: " + ", ".join(f"{totals[status]} {status.value}" for status in Status))
    return EXIT_FAILURES if totals[Status.FAILED] else EXIT_OK


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="text-to-mp3",
        description="Turn rows of a spreadsheet into translated MP3 audio.",
    )
    parser.add_argument("input", type=Path, help=".xlsx or .csv file")
    parser.add_argument("-o", "--output", type=Path, default=Path("output"), help="output folder")
    parser.add_argument("--source", default="hi", type=_language, help="language of the text")
    parser.add_argument(
        "--target", default=["en"], nargs="*", type=_language, help="languages to translate into"
    )
    parser.add_argument("--overwrite", action="store_true", help="remake files that exist")
    return parser.parse_args(argv)


def _language(code: str) -> str:
    if code not in tts_langs():
        raise argparse.ArgumentTypeError(f"unknown language code '{code}'")
    return code
