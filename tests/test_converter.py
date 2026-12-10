import pytest

from text_to_mp3.converter import Converter, Status, audio_file_name
from text_to_mp3.reader import Row
from text_to_mp3.services import ServiceError

ROW = Row(2, "1", "Gujarat", "namaste")


def fake_translate(text, source, target):
    return f"{text}:{source}>{target}"


def fake_speak(text, language, path):
    path.write_text(text, encoding="utf-8")


def run(tmp_path, rows, translate=fake_translate, speak=fake_speak, targets=("en",), **options):
    converter = Converter(translate, speak, tmp_path, "hi", list(targets), **options)
    return list(converter.convert(rows))


def statuses(results):
    return [result.status for result in results]


def test_makes_one_file_per_language(tmp_path):
    results = run(tmp_path, [ROW], targets=["en", "gu"])
    assert statuses(results) == [Status.CREATED] * 3
    assert (tmp_path / "1_Gujarat_hi.mp3").read_text() == "namaste"
    assert (tmp_path / "1_Gujarat_en.mp3").read_text() == "namaste:hi>en"
    assert (tmp_path / "1_Gujarat_gu.mp3").read_text() == "namaste:hi>gu"


def test_source_language_listed_as_target_is_made_once(tmp_path):
    assert len(run(tmp_path, [ROW], targets=["hi", "en", "en"])) == 2


def test_failed_translation_does_not_stop_other_files(tmp_path):
    def translate(text, source, target):
        if text == "bad":
            raise ServiceError("no connection")
        return text

    results = run(tmp_path, [Row(2, "1", "A", "bad"), Row(3, "2", "B", "good")], translate)
    assert statuses(results) == [Status.CREATED, Status.FAILED, Status.CREATED, Status.CREATED]
    assert results[1].detail == "no connection"


def test_failed_speech_leaves_no_file_behind(tmp_path):
    def speak(text, language, path):
        path.write_text("half an mp3")
        raise ServiceError("connection lost")

    assert statuses(run(tmp_path, [ROW], speak=speak)) == [Status.FAILED] * 2
    assert list(tmp_path.iterdir()) == []


def test_existing_files_are_skipped(tmp_path):
    run(tmp_path, [ROW])
    assert statuses(run(tmp_path, [ROW])) == [Status.SKIPPED] * 2


def test_overwrite_remakes_files(tmp_path):
    run(tmp_path, [ROW])
    changed = Row(2, "1", "Gujarat", "new text")
    assert statuses(run(tmp_path, [changed], overwrite=True)) == [Status.CREATED] * 2
    assert (tmp_path / "1_Gujarat_hi.mp3").read_text() == "new text"


def test_empty_text_fails(tmp_path):
    assert statuses(run(tmp_path, [Row(2, "1", "A", "")])) == [Status.FAILED] * 2


def test_rows_that_share_a_file_name_fail(tmp_path):
    results = run(tmp_path, [ROW, Row(3, "1", "GUJARAT", "other")])
    assert statuses(results) == [Status.CREATED] * 2 + [Status.FAILED] * 2


@pytest.mark.parametrize(
    ("number", "name", "expected"),
    [
        ("1", "New Delhi", "1_New-Delhi_en.mp3"),
        ("1", "गुजरात", "1_गुजरात_en.mp3"),
        ("1", "../../etc/passwd", "1_etcpasswd_en.mp3"),
        ("", "", "row2_en.mp3"),
    ],
)
def test_file_names(number, name, expected):
    assert audio_file_name(Row(2, number, name, "x"), "en") == expected
