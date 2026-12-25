"""Unit tests for hangman_game.game."""

from __future__ import annotations

import random

import pytest

from hangman_game.game import (
    Difficulty,
    GuessOutcome,
    HangmanGame,
    WordDeck,
    WordEntry,
)


def test_word_entry_normalizes_and_validates() -> None:
    entry = WordEntry("  python  ", "  Programming ")
    assert entry.word == "PYTHON"
    assert entry.category == "Programming"

    with pytest.raises(ValueError, match="ASCII"):
        WordEntry("py-thon", "Programming")

    with pytest.raises(ValueError, match="ASCII"):
        WordEntry("café", "Food")

    with pytest.raises(ValueError, match="empty"):
        WordEntry("PYTHON", "   ")


def test_difficulty_parsing_and_matching() -> None:
    assert Difficulty.from_string("EASY") is Difficulty.EASY
    assert Difficulty.from_string(" medium ") is Difficulty.MEDIUM
    assert Difficulty.from_string("hard") is Difficulty.HARD

    with pytest.raises(ValueError, match="Unknown difficulty"):
        Difficulty.from_string("impossible")

    assert Difficulty.EASY.matches("PIZZA")
    assert not Difficulty.EASY.matches("PYTHON")
    assert Difficulty.MEDIUM.matches("PYTHON")
    assert Difficulty.MEDIUM.matches("ELEPHANT")
    assert not Difficulty.MEDIUM.matches("ALGORITHM")
    assert Difficulty.HARD.matches("ALGORITHM")


def test_word_deck_non_repeating_and_fallback() -> None:
    entries = (
        WordEntry("PIZZA", "Food"),
        WordEntry("APPLE", "Food"),
        WordEntry("PYTHON", "Programming"),
    )
    deck = WordDeck(entries, difficulty=Difficulty.EASY, rng=random.Random(42))
    assert not deck.used_fallback

    first_cycle = {deck.draw().word, deck.draw().word}
    assert first_cycle == {"PIZZA", "APPLE"}
    # Drawing again reshuffles seamlessly.
    assert deck.draw().word in {"PIZZA", "APPLE"}

    hard_deck = WordDeck(entries, difficulty=Difficulty.HARD, rng=random.Random(1))
    assert hard_deck.used_fallback
    assert {hard_deck.draw().word, hard_deck.draw().word, hard_deck.draw().word} == {
        "PIZZA",
        "APPLE",
        "PYTHON",
    }

    with pytest.raises(ValueError):
        WordDeck((), difficulty=Difficulty.EASY)


def test_letter_guesses_win_and_edge_cases() -> None:
    game = HangmanGame(WordEntry("PIZZA", "Food"), max_wrong=6, hints_left=1)
    assert game.masked_word == "_ _ _ _ _"

    invalid_num = game.submit_guess("12")
    assert invalid_num.outcome is GuessOutcome.INVALID
    assert game.attempts_left == 6

    invalid_len = game.submit_guess("PIZ")
    assert invalid_len.outcome is GuessOutcome.INVALID
    assert game.attempts_left == 6

    assert game.submit_guess(" p ").outcome is GuessOutcome.CORRECT
    assert game.masked_word == "P _ _ _ _"
    assert game.submit_guess("P").outcome is GuessOutcome.ALREADY_GUESSED

    assert game.submit_guess("x").outcome is GuessOutcome.WRONG
    assert game.attempts_left == 5
    assert game.submit_guess("x").outcome is GuessOutcome.ALREADY_GUESSED
    assert game.attempts_left == 5

    assert game.submit_guess("i").outcome is GuessOutcome.CORRECT
    assert game.submit_guess("z").outcome is GuessOutcome.CORRECT
    assert game.masked_word == "P I Z Z _"

    win_result = game.submit_guess("a")
    assert win_result.outcome is GuessOutcome.WIN
    assert game.is_won
    assert game.is_over
    assert game.submit_guess("q").outcome is GuessOutcome.GAME_OVER


def test_full_word_guess_correct_and_wrong() -> None:
    game_win = HangmanGame(WordEntry("PYTHON", "Programming"), max_wrong=6)
    res = game_win.submit_guess("python")
    assert res.outcome is GuessOutcome.WIN
    assert game_win.is_won
    assert game_win.masked_word == "P Y T H O N"

    game_lose = HangmanGame(WordEntry("PYTHON", "Programming"), max_wrong=2)
    assert game_lose.submit_guess("PLANET").outcome is GuessOutcome.WRONG
    assert game_lose.submit_guess("PLANET").outcome is GuessOutcome.ALREADY_GUESSED
    assert game_lose.attempts_left == 1
    assert "PLANET" in game_lose.wrong_guesses_display
    loss = game_lose.submit_guess("JUNGLE")
    assert loss.outcome is GuessOutcome.LOSS
    assert game_lose.is_lost


def test_loss_after_max_wrong_guesses() -> None:
    game = HangmanGame(WordEntry("CAT", "Animals"), max_wrong=3)
    assert game.submit_guess("z").outcome is GuessOutcome.WRONG
    assert game.submit_guess("x").outcome is GuessOutcome.WRONG
    last = game.submit_guess("q")
    assert last.outcome is GuessOutcome.LOSS
    assert game.is_lost
    assert game.attempts_left == 0
    assert "CAT" in last.message


def test_hint_behavior_and_hint_win() -> None:
    game = HangmanGame(
        WordEntry("AB", "Test"),
        max_wrong=6,
        hints_left=2,
        rng=random.Random(0),
    )
    first = game.use_hint()
    assert first.outcome is GuessOutcome.CORRECT
    assert game.hints_left == 1
    assert game.hints_used == 1

    second = game.use_hint()
    assert second.outcome is GuessOutcome.WIN
    assert game.is_won
    assert game.hints_left == 0
    assert game.hints_used == 2
    assert game.use_hint().outcome is GuessOutcome.GAME_OVER

    no_hint_game = HangmanGame(WordEntry("AB", "Test"), hints_left=0)
    exhausted = no_hint_game.use_hint()
    assert exhausted.outcome is GuessOutcome.INVALID
    assert "No hints left" in exhausted.message

