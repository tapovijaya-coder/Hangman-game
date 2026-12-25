"""Simple launcher so you can run the game with `python hangman.py`."""

from __future__ import annotations

from hangman_game.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
