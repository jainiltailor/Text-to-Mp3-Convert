import pytest

from text_to_mp3.cli import main
from text_to_mp3.services import ServiceError


@pytest.fixture
def sheet(tmp_path):
    path = tmp_path / "in.csv"
    path.write_text("No,Name,Information\n1,Gujarat,नमस्ते\n", encoding="utf-8")
    return path


def run(*args, translate=lambda text, source, target: text):
    def speak(text, language, path):
        path.write_text(text, encoding="utf-8")

    return main([str(arg) for arg in args], translate, speak)


def test_success(sheet, tmp_path, capsys):
    assert run(sheet, "-o", tmp_path / "out") == 0
    assert (tmp_path / "out" / "1_Gujarat_en.mp3").exists()
    assert "Done: 2 created, 0 skipped, 0 failed" in capsys.readouterr().out


def test_no_translation(sheet, tmp_path):
    assert run(sheet, "-o", tmp_path / "out", "--target") == 0
    assert [path.name for path in (tmp_path / "out").iterdir()] == ["1_Gujarat_hi.mp3"]


def test_failure_changes_exit_code(sheet, tmp_path, capsys):
    def translate(text, source, target):
        raise ServiceError("no connection")

    assert run(sheet, "-o", tmp_path / "out", translate=translate) == 1
    assert "row 2 (en): no connection" in capsys.readouterr().err


def test_missing_input(tmp_path, capsys):
    assert run(tmp_path / "missing.xlsx") == 2
    assert "file not found" in capsys.readouterr().err


def test_no_rows(tmp_path, capsys):
    path = tmp_path / "in.csv"
    path.write_text("No,Name,Information\n")
    assert run(path) == 2
    assert "no data rows" in capsys.readouterr().err


def test_output_is_a_file(sheet, capsys):
    assert run(sheet, "-o", sheet) == 2
    assert "cannot write" in capsys.readouterr().err


def test_unknown_language(sheet):
    with pytest.raises(SystemExit) as error:
        run(sheet, "--target", "xx")
    assert error.value.code == 2
