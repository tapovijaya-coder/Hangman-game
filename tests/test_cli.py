"""End-to-end tests for hangman_game.cli."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

from hangman_game.cli import main


def _make_input(items: list[str]):
    iterator = iter(items)

    def _fake_input(_prompt: str) -> str:
        return next(iterator)

    return _fake_input


def test_cli_win_persists_stats(tmp_path: Path) -> None:
    words_file = tmp_path / "words.json"
    words_file.write_text(
        json.dumps([{"word": "PYTHON", "category": "Programming"}]),
        encoding="utf-8",
    )
    stats_file = tmp_path / "stats.json"
    stdout = io.StringIO()
    stderr = io.StringIO()

    code = main(
        [
            "--difficulty",
            "medium",
            "--words",
            str(words_file),
            "--stats-file",
            str(stats_file),
            "--no-color",
            "--seed",
            "1",
        ],
        input_fn=_make_input(["help", "hint", "python", "n"]),
        stdout=stdout,
        stderr=stderr,
    )

    assert code == 0
    assert stderr.getvalue() == ""
    output = stdout.getvalue()
    assert "Amazing! You solved the word: PYTHON" in output
    assert "Wins: 1 | Losses: 0" in output

    saved = json.loads(stats_file.read_text(encoding="utf-8"))
    assert saved["wins"] == 1
    assert saved["losses"] == 0
    assert saved["hints_used"] == 1
    assert saved["best_streak"] == 1


def test_cli_interactive_difficulty_and_eof_exit() -> None:
    stdout = io.StringIO()
    stderr = io.StringIO()

    def _eof_input(_prompt: str) -> str:
        raise EOFError

    code = main(["--no-stats", "--no-color"], input_fn=_eof_input, stdout=stdout, stderr=stderr)
    assert code == 0
    assert "Goodbye!" in stdout.getvalue()


def test_cli_bad_words_file_returns_nonzero(tmp_path: Path) -> None:
    stdout = io.StringIO()
    stderr = io.StringIO()
    code = main(
        ["--words", str(tmp_path / "missing.json"), "--no-stats", "--no-color"],
        input_fn=_make_input([]),
        stdout=stdout,
        stderr=stderr,
    )
    assert code == 1
    assert "Error:" in stderr.getvalue()


def test_cli_loss_flow_with_launcher_subprocess() -> None:
    proc = subprocess.run(
        [sys.executable, "hangman.py", "--difficulty", "easy", "--no-stats", "--no-color", "--seed", "7"],
        input="quit\n",
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "Welcome to Hangman!" in proc.stdout
    assert "Thanks for playing!" in proc.stdout


def test_cli_version_flag() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "hangman_game", "--version"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "hangman 1.0.0" in proc.stdout

