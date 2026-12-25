"""Unit tests for hangman_game.storage."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hangman_game.game import Difficulty
from hangman_game.storage import (
    GameStats,
    WordLoadError,
    load_stats,
    load_words,
    save_stats,
)


def test_bundled_words_valid_and_cover_all_difficulties() -> None:
    words = load_words()
    assert len(words) >= 30
    assert len({entry.word for entry in words}) == len(words)
    for difficulty in Difficulty:
        matching = [entry for entry in words if difficulty.matches(entry.word)]
        assert len(matching) >= 5, f"Too few words for {difficulty.label}"


def test_custom_words_deduplicates_and_normalizes(tmp_path: Path) -> None:
    custom = tmp_path / "words.json"
    custom.write_text(
        json.dumps(
            [
                {"word": "apple", "category": "Fruit"},
                {"word": "APPLE", "category": "Duplicate"},
                {"word": "banana", "category": "Fruit"},
            ]
        ),
        encoding="utf-8",
    )
    loaded = load_words(custom)
    assert len(loaded) == 2
    assert loaded[0].word == "APPLE"
    assert loaded[1].word == "BANANA"


@pytest.mark.parametrize(
    "payload",
    [
        "{not valid json",
        "[]",
        '{"word": "TEST", "category": "Cat"}',
        '["just a string"]',
        '[{"word": 123, "category": "Cat"}]',
        '[{"word": "BAD-WORD", "category": "Cat"}]',
        '[{"word": "GOOD", "category": "   "}]',
    ],
)
def test_invalid_word_files_raise_word_load_error(tmp_path: Path, payload: str) -> None:
    bad_file = tmp_path / "bad.json"
    bad_file.write_text(payload, encoding="utf-8")
    with pytest.raises(WordLoadError):
        load_words(bad_file)


def test_missing_word_file_raises_word_load_error(tmp_path: Path) -> None:
    with pytest.raises(WordLoadError, match="Could not read"):
        load_words(tmp_path / "does_not_exist.json")


def test_stats_roundtrip_and_streaks(tmp_path: Path) -> None:
    stats_path = tmp_path / "nested" / "stats.json"
    stats, warning = load_stats(stats_path)
    assert warning is None
    assert stats == GameStats()

    stats.record_win(hints_used=1)
    stats.record_win(hints_used=0)
    stats.record_loss(hints_used=2)
    stats.record_win(hints_used=0)

    assert stats.wins == 3
    assert stats.losses == 1
    assert stats.current_streak == 1
    assert stats.best_streak == 2
    assert stats.hints_used == 3
    assert stats.win_rate == pytest.approx(75.0)

    save_stats(stats_path, stats)
    reloaded, reload_warning = load_stats(stats_path)
    assert reload_warning is None
    assert reloaded == stats
    # Ensure no temp files were left behind.
    assert [p.name for p in stats_path.parent.iterdir()] == ["stats.json"]


def test_corrupted_stats_file_returns_warning(tmp_path: Path) -> None:
    stats_path = tmp_path / "stats.json"
    stats_path.write_text('{"wins": -5}', encoding="utf-8")

    stats, warning = load_stats(stats_path)
    assert stats == GameStats()
    assert warning is not None
    assert "Warning" in warning

