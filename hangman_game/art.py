"""ASCII art definitions for the Hangman game."""

from __future__ import annotations

HANGMAN_STAGES: tuple[str, ...] = (
    """\
  +---+
  |   |
      |
      |
      |
      |
=========""",
    """\
  +---+
  |   |
  O   |
      |
      |
      |
=========""",
    """\
  +---+
  |   |
  O   |
  |   |
      |
      |
=========""",
    """\
  +---+
  |   |
  O   |
 /|   |
      |
      |
=========""",
    """\
  +---+
  |   |
  O   |
 /|\\  |
      |
      |
=========""",
    """\
  +---+
  |   |
  O   |
 /|\\  |
 /    |
      |
=========""",
    """\
  +---+
  |   |
  O   |
 /|\\  |
 / \\  |
      |
=========""",
)

MAX_WRONG_GUESSES: int = len(HANGMAN_STAGES) - 1

