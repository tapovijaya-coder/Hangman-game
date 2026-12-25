"""Production-ready Hangman CLI game package."""

from __future__ import annotations

from hangman_game.game import (
    Difficulty,
    GuessOutcome,
    GuessResult,
    HangmanGame,
    WordDeck,
    WordEntry,
)

__version__ = "1.0.0"

__all__ = [
    "Difficulty",
    "GuessOutcome",
    "GuessResult",
    "HangmanGame",
    "WordDeck",
    "WordEntry",
    "__version__",
]

