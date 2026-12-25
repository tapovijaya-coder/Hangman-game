"""Allow running the package via `python -m hangman_game`."""

from __future__ import annotations

from hangman_game.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
