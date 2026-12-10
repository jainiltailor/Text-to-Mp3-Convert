# Text to MP3

[![CI](https://github.com/jainiltailor/Text-to-Mp3-Convert/actions/workflows/ci.yml/badge.svg)](https://github.com/jainiltailor/Text-to-Mp3-Convert/actions/workflows/ci.yml)

A command-line tool that reads text from a spreadsheet, translates it, and saves each row as spoken MP3 audio. It translates Hindi to English by default and supports other languages.

Listen to a sample: [Hindi](examples/sample_hi.mp3) · [English](examples/sample_en.mp3)

## Features

- **Excel or CSV input**, with one or more target languages
- **One bad row doesn't stop the rest:** each failure is reported with its row number
- **Retries** when the network or Google's services fail temporarily
- **Safe to re-run:** finished files are skipped, and a half-made file is never kept

## Install

Needs Python 3.10 or later, and an internet connection when it runs.

```bash
git clone https://github.com/jainiltailor/Text-to-Mp3-Convert.git
cd Text-to-Mp3-Convert
python -m pip install .
```

## Usage

```bash
# Hindi to English, saved in ./output
text-to-mp3 examples/sample.xlsx

# Hindi to English and Gujarati, saved in ./audio
text-to-mp3 examples/sample.xlsx --target en gu -o audio
```

If the command isn't found, use `python -m text_to_mp3` instead.

The spreadsheet needs these three columns, in any order:

| No | Name | Information |
|---|---|---|
| 1 | Gujarat | गुजरात, भारत का एक प्रमुख राज्य है |

That row makes `1_Gujarat_hi.mp3` and `1_Gujarat_en.mp3`.

| Option | Default | Description |
|---|---|---|
| `-o`, `--output` | `output` | Output folder |
| `--source` | `hi` | Language of the text |
| `--target` | `en` | Languages to translate into; leave empty for none |
| `--overwrite` | off | Remake files that already exist |

| Exit code | Meaning |
|---|---|
| `0` | Every file was made or already existed |
| `1` | Some files failed |
| `2` | Bad options or input file |

## How it works

```mermaid
flowchart LR
    S[Spreadsheet] --> R[reader<br/>checks rows]
    R --> C[converter<br/>one file per language]
    C --> T[services<br/>Google Translate and gTTS]
    T --> M[MP3 files]
```

- **The network code is in one module.** The converter receives its translate and speak functions, so the tests use fakes and need no internet.
- **Files are written under a temporary name first.** An interrupted run can't leave a broken MP3 that the next run would skip.
- **Only temporary errors are retried.** A lost connection may recover; text that is too long won't.

## Limitations

- It uses Google's free, unofficial endpoints through [deep-translator](https://pypi.org/project/deep-translator/) and [gTTS](https://pypi.org/project/gTTS/), which may limit heavy use.
- Only rows under 5,000 characters can be translated.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
ruff check .
ruff format .
```

## Licence

[MIT](LICENSE)
