"""Command-line interface for the Hangman game."""

from __future__ import annotations

import argparse
import os
import random
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TextIO

from hangman_game import __version__
from hangman_game.art import HANGMAN_STAGES, MAX_WRONG_GUESSES
from hangman_game.game import (
    Difficulty,
    GuessOutcome,
    HangmanGame,
    WordDeck,
)
from hangman_game.storage import (
    GameStats,
    WordLoadError,
    default_stats_path,
    load_stats,
    load_words,
    save_stats,
)

InputFn = Callable[[str], str]


class Theme:
    """Minimal ANSI color helper that automatically disables colors when unsupported."""

    _RESET = "\033[0m"
    _BOLD = "\033[1m"
    _CYAN = "\033[36m"
    _GREEN = "\033[32m"
    _RED = "\033[31m"
    _YELLOW = "\033[33m"
    _DIM = "\033[2m"

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        if not self.enabled:
            return text
        return f"{code}{text}{self._RESET}"

    def bold(self, text: str) -> str:
        return self._wrap(self._BOLD, text)

    def info(self, text: str) -> str:
        return self._wrap(self._CYAN, text)

    def success(self, text: str) -> str:
        return self._wrap(self._GREEN, text)

    def error(self, text: str) -> str:
        return self._wrap(self._RED, text)

    def warn(self, text: str) -> str:
        return self._wrap(self._YELLOW, text)

    def dim(self, text: str) -> str:
        return self._wrap(self._DIM, text)


def _should_enable_color(no_color_flag: bool, stream: TextIO) -> bool:
    if no_color_flag or "NO_COLOR" in os.environ:
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def _safe_input(prompt: str, input_fn: InputFn) -> str | None:
    """Read input cleanly, returning None on EOF or Ctrl+C."""
    try:
        return input_fn(prompt)
    except (EOFError, KeyboardInterrupt):
        return None


def _style_message(message: str, outcome: GuessOutcome | None, theme: Theme) -> str:
    if outcome in (GuessOutcome.WIN, GuessOutcome.CORRECT):
        return theme.success(message)
    if outcome in (GuessOutcome.LOSS, GuessOutcome.WRONG):
        return theme.error(message)
    if outcome in (GuessOutcome.ALREADY_GUESSED, GuessOutcome.INVALID):
        return theme.warn(message)
    return theme.info(message)


def render_board(
    game: HangmanGame,
    difficulty: Difficulty,
    stats: GameStats,
    message: str,
    outcome: GuessOutcome | None,
    theme: Theme,
) -> str:
    """Render the full game board as a clean, readable string."""
    stage_index = min(game.wrong_count, MAX_WRONG_GUESSES)
    art = HANGMAN_STAGES[stage_index]
    art_colored = theme.error(art) if game.is_lost else art

    lines = [
        "",
        theme.bold("=" * 44),
        theme.bold("               HANGMAN GAME"),
        theme.bold("=" * 44),
        art_colored,
        f"Difficulty    : {difficulty.label.capitalize()}",
        f"Category      : {theme.info(game.category)}",
        f"Word          : {theme.bold(game.masked_word)}  ({len(game.word)} letters)",
        f"Attempts left : {game.attempts_left} / {game.max_wrong}",
        f"Hints left    : {game.hints_left}",
        f"Wrong guesses : {game.wrong_guesses_display}",
        theme.dim(
            f"Record        : {stats.wins}W - {stats.losses}L "
            f"(Streak: {stats.current_streak} | Best: {stats.best_streak})"
        ),
        "-" * 44,
    ]
    if message:
        lines.append(_style_message(message, outcome, theme))
    return "\n".join(lines)


def _format_help() -> str:
    return (
        "Commands:\n"
        "  <letter>  Guess a single letter (A-Z)\n"
        "  <word>    Guess the entire word at once (wrong guess costs 1 attempt)\n"
        "  hint      Reveal one hidden letter (uses 1 hint)\n"
        "  help      Show these instructions\n"
        "  quit      Exit the game (or press Ctrl+C)"
    )


def choose_difficulty(
    input_fn: InputFn,
    out: TextIO,
    theme: Theme,
) -> Difficulty | None:
    """Interactively prompt the player for a difficulty level (Enter = medium)."""
    out.write(
        "\nChoose difficulty:\n"
        "  1) Easy   (short words, 2 hints)\n"
        "  2) Medium (normal words, 1 hint)  [default]\n"
        "  3) Hard   (long words, 0 hints)\n"
    )
    choices = {
        "": Difficulty.MEDIUM,
        "1": Difficulty.EASY,
        "easy": Difficulty.EASY,
        "2": Difficulty.MEDIUM,
        "medium": Difficulty.MEDIUM,
        "3": Difficulty.HARD,
        "hard": Difficulty.HARD,
    }
    while True:
        raw = _safe_input("Select [1/2/3] or 'quit': ", input_fn)
        if raw is None:
            return None
        normalized = raw.strip().lower()
        if normalized in ("quit", "exit"):
            return None
        if normalized in choices:
            return choices[normalized]
        out.write(theme.warn("Please enter 1, 2, 3, or press Enter for Medium.\n"))


def play_round(
    game: HangmanGame,
    difficulty: Difficulty,
    stats: GameStats,
    input_fn: InputFn,
    out: TextIO,
    theme: Theme,
) -> str:
    """Run one interactive round. Returns 'win', 'loss', or 'quit'."""
    message = "Guess a letter, the full word, or type 'help'."
    outcome: GuessOutcome | None = None

    while True:
        out.write(render_board(game, difficulty, stats, message, outcome, theme) + "\n")

        if game.is_won:
            return "win"
        if game.is_lost:
            return "loss"

        raw = _safe_input("Your guess: ", input_fn)
        if raw is None:
            out.write("\nExiting game...\n")
            return "quit"

        command = raw.strip().lower()
        if command in ("quit", "exit"):
            return "quit"
        if command == "help":
            message = _format_help()
            outcome = None
            continue
        if command == "hint":
            result = game.use_hint()
            message = result.message
            outcome = result.outcome
            continue

        result = game.submit_guess(raw)
        message = result.message
        outcome = result.outcome


def ask_play_again(input_fn: InputFn, out: TextIO, theme: Theme) -> bool:
    """Ask the player whether to start another round."""
    while True:
        raw = _safe_input("\nPlay again? (y/n): ", input_fn)
        if raw is None:
            return False
        answer = raw.strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no", "quit", "exit"):
            return False
        out.write(theme.warn("Please type 'y' for yes or 'n' for no.\n"))


def build_parser() -> argparse.ArgumentParser:
    """Construct the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="hangman",
        description="Play a clear, easy-to-use Hangman game in your terminal.",
    )
    parser.add_argument(
        "-d",
        "--difficulty",
        choices=[d.label for d in Difficulty],
        default=None,
        help="Set difficulty level (skips the startup prompt).",
    )
    parser.add_argument(
        "-w",
        "--words",
        type=Path,
        default=None,
        help='Path to a custom JSON word list ([{"word": "...", "category": "..."}]).',
    )
    parser.add_argument(
        "--stats-file",
        type=Path,
        default=None,
        help="Path to the JSON file used to save win/loss stats.",
    )
    parser.add_argument(
        "--no-stats",
        action="store_true",
        help="Do not load or save persistent stats.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI terminal colors.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for reproducible word selection.",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def _persist_stats(
    stats_path: Path | None,
    stats: GameStats,
    err: TextIO,
    theme: Theme,
) -> None:
    if stats_path is None:
        return
    try:
        save_stats(stats_path, stats)
    except OSError as exc:
        err.write(theme.warn(f"Warning: Could not save stats to '{stats_path}': {exc}\n"))


def main(
    argv: Sequence[str] | None = None,
    *,
    input_fn: InputFn = input,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """Entry point for the Hangman CLI. Returns a process exit code."""
    out = stdout if stdout is not None else sys.stdout
    err = stderr if stderr is not None else sys.stderr

    parser = build_parser()
    args = parser.parse_args(argv)
    theme = Theme(enabled=_should_enable_color(args.no_color, out))

    try:
        words = load_words(args.words)
    except WordLoadError as exc:
        err.write(f"Error: {exc}\n")
        return 1

    stats_path: Path | None = None
    if not args.no_stats:
        stats_path = args.stats_file if args.stats_file is not None else default_stats_path()
        stats, warning = load_stats(stats_path)
        if warning:
            err.write(theme.warn(warning + "\n"))
    else:
        stats = GameStats()

    out.write(theme.bold("\nWelcome to Hangman!\n"))
    out.write(_format_help() + "\n")

    if args.difficulty is not None:
        difficulty = Difficulty.from_string(args.difficulty)
    else:
        chosen = choose_difficulty(input_fn, out, theme)
        if chosen is None:
            out.write("\nGoodbye!\n")
            return 0
        difficulty = chosen

    rng = random.Random(args.seed)
    deck = WordDeck(words, difficulty=difficulty, rng=rng)
    if deck.used_fallback:
        out.write(
            theme.warn(
                f"\nNote: No words matched '{difficulty.label}' length range; "
                "using all words from your list.\n"
            )
        )

    while True:
        entry = deck.draw()
        game = HangmanGame(
            entry=entry,
            max_wrong=MAX_WRONG_GUESSES,
            hints_left=difficulty.hints,
            rng=rng,
        )
        result = play_round(game, difficulty, stats, input_fn, out, theme)
        if result == "quit":
            break

        if result == "win":
            stats.record_win(hints_used=game.hints_used)
        elif result == "loss":
            stats.record_loss(hints_used=game.hints_used)

        _persist_stats(stats_path, stats, err, theme)
        out.write(
            f"\nScore -> Wins: {stats.wins} | Losses: {stats.losses} "
            f"| Win rate: {stats.win_rate:.0f}% | Streak: {stats.current_streak}\n"
        )

        if not ask_play_again(input_fn, out, theme):
            break

    out.write(
        f"\nThanks for playing! Final record: "
        f"{stats.wins}W - {stats.losses}L (Best streak: {stats.best_streak})\n\n"
    )
    return 0

