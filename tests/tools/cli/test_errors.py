from __future__ import annotations

import os
from pathlib import Path

import pytest
from click.testing import CliRunner

import vecscript as vs
from vecscript.tools.cli import app, main


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_missing_file_is_one_line_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["render", "does-not-exist.svg"]) == 2
    err = capsys.readouterr().err
    assert "error:" in err and "Traceback" not in err


def test_usage_errors_exit_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["draw", "no-such-shape"]) == 2
    assert "no-such-shape" in capsys.readouterr().err
    assert main(["no-such-command"]) == 2
    assert main(["draw", "star", "--size", "wide"]) == 2


def test_no_arguments_shows_help(runner: CliRunner) -> None:
    result = runner.invoke(app, [])
    assert result.exit_code == 0 and "Commands:" in result.output


def test_version(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0 and result.output.strip() == f"vecscript {vs.__version__}"


def test_every_command_has_help(runner: CliRunner) -> None:
    for name in app.list_commands(None):
        assert runner.invoke(app, [name, "--help"]).exit_code == 0


def test_draw_writes_to_a_file(runner: CliRunner, tmp_path: Path) -> None:
    target = tmp_path / "star.svg"
    assert runner.invoke(app, ["draw", "star", "--size", "50", "--compact", "-o", str(target)]).exit_code == 0
    assert target.read_text().startswith("<?xml")


def _project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = vs.Project.new(tmp_path / "card").root
    monkeypatch.chdir(root)
    return root


def test_build_names_the_failing_line_of_the_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                     capsys: pytest.CaptureFixture[str]) -> None:
    root = _project(tmp_path, monkeypatch)
    main_py = root / "main.py"
    main_py.write_text(main_py.read_text(encoding="utf-8").replace(
        '    """Draw the page."""\n', '    """Draw the page."""\n    1 / 0\n'), encoding="utf-8")
    assert main(["build", "-f", "svg"]) == 1
    err = capsys.readouterr().err
    assert "Traceback" not in err and len(err.strip().splitlines()) == 1
    assert "error: main.py:" in err and "in build: ZeroDivisionError: division by zero" in err


@pytest.mark.parametrize(("edit", "message"), [
    (("size =", "sise ="), "vecscript.toml: unknown key 'project.sise'; did you mean 'size'?"),
    (('"svg", "png"', '"svgg"'), "vecscript.toml: outputs.formats: unknown format 'svgg'; did you mean 'svg'?"),
    (("main:build", "main:bulid"), "main.py has no 'bulid'; did you mean 'build'?"),
    (("main:build", "mian:build"), "no module 'mian' in .; did you mean 'main'?"),
    (('"theme.toml"', '"papr"'), "project.theme: unknown theme 'papr'; did you mean 'paper'?"),
])
def test_build_config_mistakes_are_one_line_with_a_hint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                         capsys: pytest.CaptureFixture[str], edit: tuple[str, str],
                                                         message: str) -> None:
    root = _project(tmp_path, monkeypatch)
    manifest = root / "vecscript.toml"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace(*edit, 1), encoding="utf-8")
    assert main(["build"]) == 2
    err = capsys.readouterr().err
    assert message in err and str(root) not in err


def test_build_reports_what_it_wrote_in_one_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    _project(tmp_path, monkeypatch)
    assert main(["build"]) == 0
    assert capsys.readouterr().out == f"wrote 2 files to output{os.sep}: card.svg, card.png\n"
