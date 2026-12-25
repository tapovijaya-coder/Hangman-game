# Hangman Game (Python)

A clear, easy-to-use, well-structured Hangman game for the terminal using only Python's standard library (no external dependencies required).

## Quick Start

Run directly from this folder:

```powershell
python hangman.py
```

Or run as a module:

```powershell
python -m hangman_game
```

Or install it as a command (`hangman`):

```powershell
pip install .
hangman
```

## How to Play

1. Choose a difficulty (`1` Easy, `2` Medium [default], `3` Hard).
2. Type one of the following each turn:
   - A **single letter** (`a–z`)
   - The **full word** (a wrong full-word guess costs 1 attempt)
   - `hint` to reveal one hidden letter (Easy: 2, Medium: 1, Hard: 0)
   - `help` to show commands again
   - `quit` (or `Ctrl+C`) to exit safely

Your wins, losses, win rate, and streaks are saved automatically in `~/.hangman/stats.json`.

## Command-Line Options

| Option | Description |
| --- | --- |
| `-d, --difficulty {easy,medium,hard}` | Skip the startup prompt and pick difficulty |
| `-w, --words PATH` | Load a custom JSON word list |
| `--stats-file PATH` | Store stats at a custom file path |
| `--no-stats` | Disable loading and saving stats |
| `--no-color` | Turn off ANSI terminal colors (also respects `NO_COLOR`) |
| `--seed INT` | Use a fixed seed for reproducible word selection |
| `-v, --version` | Show version number |

### Custom Word List Format

Pass a JSON file with `--words my_words.json`:

```json
[
  {"word": "PYTHON", "category": "Programming"},
  {"word": "PLANET", "category": "Space"}
]
```

## Project Structure

```text
hangman.py                  # Simple launcher (`python hangman.py`)
pyproject.toml              # Packaging & tool configuration
hangman_game/
  __init__.py               # Public exports and version
  __main__.py               # Enables `python -m hangman_game`
  art.py                    # ASCII gallows stages
  game.py                   # Pure game logic (no terminal I/O)
  storage.py                # Word validation & atomic JSON stats persistence
  cli.py                    # Argument parsing, rendering & interactive loop
  data/words.json           # Bundled categorized word list
tests/
  test_game.py              # Core logic unit tests
  test_storage.py           # Word loader & stats persistence tests
  test_cli.py               # End-to-end CLI tests
```

## Running Tests

```powershell
python -m pytest
```

