"""Word list loading/validation and atomic persistent player statistics."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from hangman_game.game import WordEntry


class WordLoadError(ValueError):
    """Raised when a word list file cannot be read or fails validation."""


def load_words(path: Path | None = None) -> tuple[WordEntry, ...]:
    """Load and validate word entries from a JSON file or the bundled default."""
    source_label = str(path) if path is not None else "bundled words.json"
    try:
        if path is None:
            raw_text = (
                resources.files("hangman_game.data")
                .joinpath("words.json")
                .read_text(encoding="utf-8")
            )
        else:
            raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise WordLoadError(f"Could not read word file '{source_label}': {exc}") from exc

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise WordLoadError(
            f"Invalid JSON in word file '{source_label}': {exc.msg} (line {exc.lineno})."
        ) from exc

    if not isinstance(data, list) or not data:
        raise WordLoadError(
            f"Word file '{source_label}' must contain a non-empty JSON list."
        )

    entries: list[WordEntry] = []
    seen_words: set[str] = set()

    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise WordLoadError(
                f"Word file '{source_label}' entry #{index} must be an object "
                'with "word" and "category" keys.'
            )
        word_val = item.get("word")
        category_val = item.get("category")
        if not isinstance(word_val, str) or not isinstance(category_val, str):
            raise WordLoadError(
                f"Word file '{source_label}' entry #{index} must have string "
                '"word" and "category" values.'
            )
        try:
            entry = WordEntry(word=word_val, category=category_val)
        except ValueError as exc:
            raise WordLoadError(
                f"Word file '{source_label}' entry #{index}: {exc}"
            ) from exc

        if entry.word not in seen_words:
            seen_words.add(entry.word)
            entries.append(entry)

    return tuple(entries)


@dataclass
class GameStats:
    """Cumulative player statistics persisted across sessions."""

    wins: int = 0
    losses: int = 0
    current_streak: int = 0
    best_streak: int = 0
    hints_used: int = 0

    @property
    def games_played(self) -> int:
        """Return total completed games."""
        return self.wins + self.losses

    @property
    def win_rate(self) -> float:
        """Return win percentage from 0.0 to 100.0."""
        if self.games_played == 0:
            return 0.0
        return (self.wins / self.games_played) * 100.0

    def record_win(self, hints_used: int = 0) -> None:
        """Update stats after a won round."""
        self.wins += 1
        self.current_streak += 1
        self.best_streak = max(self.best_streak, self.current_streak)
        self.hints_used += max(0, hints_used)

    def record_loss(self, hints_used: int = 0) -> None:
        """Update stats after a lost round."""
        self.losses += 1
        self.current_streak = 0
        self.hints_used += max(0, hints_used)

    def to_dict(self) -> dict[str, int]:
        """Serialize stats to a plain JSON-compatible dictionary."""
        return {
            "wins": self.wins,
            "losses": self.losses,
            "current_streak": self.current_streak,
            "best_streak": self.best_streak,
            "hints_used": self.hints_used,
        }

    @classmethod
    def from_dict(cls, data: Any) -> GameStats:
        """Deserialize and validate stats from parsed JSON data."""
        if not isinstance(data, dict):
            raise ValueError("Stats JSON must be an object.")

        def _non_negative_int(key: str) -> int:
            value = data.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"Stats field '{key}' must be a non-negative integer.")
            return value

        stats = cls(
            wins=_non_negative_int("wins"),
            losses=_non_negative_int("losses"),
            current_streak=_non_negative_int("current_streak"),
            best_streak=_non_negative_int("best_streak"),
            hints_used=_non_negative_int("hints_used"),
        )
        if stats.best_streak < stats.current_streak:
            stats.best_streak = stats.current_streak
        return stats


def default_stats_path() -> Path:
    """Return the default per-user stats file location."""
    return Path.home() / ".hangman" / "stats.json"


def load_stats(path: Path) -> tuple[GameStats, str | None]:
    """Load player stats from disk, returning a warning message if invalid."""
    if not path.exists():
        return GameStats(), None

    try:
        raw_text = path.read_text(encoding="utf-8")
        parsed = json.loads(raw_text)
        return GameStats.from_dict(parsed), None
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return (
            GameStats(),
            f"Warning: Could not load stats from '{path}' ({exc}). Starting fresh.",
        )


def save_stats(path: Path, stats: GameStats) -> None:
    """Atomically write player stats to disk so interrupted writes don't corrupt it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(stats.to_dict(), indent=2) + "\n"

    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".stats_",
            suffix=".tmp",
            delete=False,
        ) as temp_file:
            temp_name = temp_file.name
            temp_file.write(payload)
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_name, path)
        temp_name = None
    finally:
        if temp_name is not None:
            try:
                os.unlink(temp_name)
            except OSError:
                pass

