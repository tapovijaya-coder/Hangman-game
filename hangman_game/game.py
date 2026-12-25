"""Core game logic for Hangman (pure domain layer, no terminal I/O)."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Sequence

from hangman_game.art import MAX_WRONG_GUESSES


class Difficulty(Enum):
    """Difficulty levels controlling word length range and hint allowance."""

    EASY = ("easy", 2, 1, 5)
    MEDIUM = ("medium", 1, 6, 8)
    HARD = ("hard", 0, 9, None)

    def __init__(
        self,
        label: str,
        hints: int,
        min_length: int,
        max_length: int | None,
    ) -> None:
        self.label = label
        self.hints = hints
        self.min_length = min_length
        self.max_length = max_length

    def matches(self, word: str) -> bool:
        """Return True if a word falls within this difficulty's length range."""
        length = len(word)
        if length < self.min_length:
            return False
        if self.max_length is not None and length > self.max_length:
            return False
        return True

    @classmethod
    def from_string(cls, value: str) -> Difficulty:
        """Parse a difficulty name case-insensitively."""
        normalized = value.strip().lower()
        for difficulty in cls:
            if difficulty.label == normalized:
                return difficulty
        raise ValueError(
            f"Unknown difficulty {value!r}. Choose from: easy, medium, hard."
        )


def is_ascii_alpha(value: str) -> bool:
    """Return True if value is non-empty and contains only ASCII letters A-Z/a-z."""
    return bool(value) and value.isascii() and value.isalpha()


@dataclass(frozen=True)
class WordEntry:
    """Immutable target word paired with its category clue."""

    word: str
    category: str

    def __post_init__(self) -> None:
        normalized_word = self.word.strip().upper()
        normalized_category = self.category.strip()
        if not is_ascii_alpha(normalized_word):
            raise ValueError(
                f"Invalid word {self.word!r}: must contain only ASCII letters A-Z."
            )
        if not normalized_category:
            raise ValueError(
                f"Invalid category for word {normalized_word!r}: cannot be empty."
            )
        object.__setattr__(self, "word", normalized_word)
        object.__setattr__(self, "category", normalized_category)


class GuessOutcome(Enum):
    """Possible outcomes from a player guess or hint request."""

    CORRECT = "correct"
    WRONG = "wrong"
    ALREADY_GUESSED = "already_guessed"
    INVALID = "invalid"
    WIN = "win"
    LOSS = "loss"
    GAME_OVER = "game_over"


@dataclass(frozen=True)
class GuessResult:
    """Structured result returned after handling a guess or hint."""

    outcome: GuessOutcome
    guess: str
    message: str


class WordDeck:
    """Non-repeating shuffled deck of words filtered by difficulty."""

    def __init__(
        self,
        words: Sequence[WordEntry],
        difficulty: Difficulty = Difficulty.MEDIUM,
        rng: random.Random | None = None,
    ) -> None:
        if not words:
            raise ValueError("WordDeck requires at least one WordEntry.")
        self._rng = rng if rng is not None else random.Random()
        self._difficulty = difficulty
        filtered = [entry for entry in words if difficulty.matches(entry.word)]
        # Fall back to the full list when a custom word file has no matching lengths.
        self._pool: tuple[WordEntry, ...] = tuple(filtered if filtered else words)
        self._remaining: list[WordEntry] = []
        self._used_fallback: bool = not bool(filtered)
        self._refill()

    @property
    def difficulty(self) -> Difficulty:
        """Return the difficulty associated with this deck."""
        return self._difficulty

    @property
    def used_fallback(self) -> bool:
        """Return True if no words matched the difficulty range and all were used."""
        return self._used_fallback

    def _refill(self) -> None:
        self._remaining = list(self._pool)
        self._rng.shuffle(self._remaining)

    def draw(self) -> WordEntry:
        """Draw the next word, reshuffling automatically once exhausted."""
        if not self._remaining:
            self._refill()
        return self._remaining.pop()


@dataclass
class HangmanGame:
    """Stateful Hangman round supporting letter guesses, full-word guesses, and hints."""

    entry: WordEntry
    max_wrong: int = MAX_WRONG_GUESSES
    hints_left: int = 1
    rng: random.Random = field(default_factory=random.Random)
    guessed_letters: set[str] = field(default_factory=set)
    wrong_letters: set[str] = field(default_factory=set)
    wrong_words: set[str] = field(default_factory=set)
    hints_used: int = 0

    def __post_init__(self) -> None:
        if self.max_wrong < 1:
            raise ValueError("max_wrong must be at least 1.")
        if self.hints_left < 0:
            raise ValueError("hints_left cannot be negative.")

    @property
    def word(self) -> str:
        """Return the uppercase target word."""
        return self.entry.word

    @property
    def category(self) -> str:
        """Return the category clue for the target word."""
        return self.entry.category

    @property
    def wrong_count(self) -> int:
        """Return total wrong guesses (letters plus full-word attempts)."""
        return len(self.wrong_letters) + len(self.wrong_words)

    @property
    def attempts_left(self) -> int:
        """Return remaining wrong guesses allowed before losing."""
        return max(0, self.max_wrong - self.wrong_count)

    @property
    def is_won(self) -> bool:
        """Return True if all unique letters in the target word are revealed."""
        return all(letter in self.guessed_letters for letter in self.word)

    @property
    def is_lost(self) -> bool:
        """Return True if wrong guesses have reached max_wrong."""
        return self.wrong_count >= self.max_wrong

    @property
    def is_over(self) -> bool:
        """Return True if the round has ended in a win or a loss."""
        return self.is_won or self.is_lost

    @property
    def masked_word(self) -> str:
        """Return the word formatted with spaces and underscores for hidden letters."""
        return " ".join(
            letter if letter in self.guessed_letters else "_" for letter in self.word
        )

    @property
    def wrong_guesses_display(self) -> str:
        """Return a readable sorted summary of wrong guesses."""
        items = sorted(self.wrong_letters) + sorted(self.wrong_words)
        return ", ".join(items) if items else "None"

    def submit_guess(self, raw_input: str) -> GuessResult:
        """Evaluate a single-letter or full-word guess."""
        if self.is_over:
            return GuessResult(
                GuessOutcome.GAME_OVER,
                "",
                "This round is already over. Start a new game to play again.",
            )

        guess = raw_input.strip().upper()
        if not is_ascii_alpha(guess):
            return GuessResult(
                GuessOutcome.INVALID,
                guess,
                f"Enter one letter (A-Z) or the full {len(self.word)}-letter word.",
            )

        if len(guess) == 1:
            return self._guess_letter(guess)

        if len(guess) == len(self.word):
            return self._guess_word(guess)

        return GuessResult(
            GuessOutcome.INVALID,
            guess,
            f"Enter one letter (A-Z) or a {len(self.word)}-letter word guess.",
        )

    def _guess_letter(self, letter: str) -> GuessResult:
        if letter in self.guessed_letters or letter in self.wrong_letters:
            return GuessResult(
                GuessOutcome.ALREADY_GUESSED,
                letter,
                f"You already guessed '{letter}'. Try a different letter.",
            )

        if letter in self.word:
            self.guessed_letters.add(letter)
            if self.is_won:
                return GuessResult(
                    GuessOutcome.WIN,
                    letter,
                    f"Congratulations! You guessed the word: {self.word}",
                )
            return GuessResult(
                GuessOutcome.CORRECT,
                letter,
                f"Good job! '{letter}' is in the word.",
            )

        self.wrong_letters.add(letter)
        if self.is_lost:
            return GuessResult(
                GuessOutcome.LOSS,
                letter,
                f"Game Over! The word was: {self.word}",
            )
        return GuessResult(
            GuessOutcome.WRONG,
            letter,
            f"Sorry, '{letter}' is NOT in the word.",
        )

    def _guess_word(self, word_guess: str) -> GuessResult:
        if word_guess in self.wrong_words:
            return GuessResult(
                GuessOutcome.ALREADY_GUESSED,
                word_guess,
                f"You already tried '{word_guess}'. Try something else.",
            )

        if word_guess == self.word:
            self.guessed_letters.update(self.word)
            return GuessResult(
                GuessOutcome.WIN,
                word_guess,
                f"Amazing! You solved the word: {self.word}",
            )

        self.wrong_words.add(word_guess)
        if self.is_lost:
            return GuessResult(
                GuessOutcome.LOSS,
                word_guess,
                f"Game Over! The word was: {self.word}",
            )
        return GuessResult(
            GuessOutcome.WRONG,
            word_guess,
            f"Sorry, '{word_guess}' is not the word.",
        )

    def use_hint(self) -> GuessResult:
        """Reveal one random unguessed letter if hints remain."""
        if self.is_over:
            return GuessResult(
                GuessOutcome.GAME_OVER,
                "",
                "This round is already over.",
            )

        if self.hints_left <= 0:
            return GuessResult(
                GuessOutcome.INVALID,
                "",
                "No hints left for this round. Keep guessing!",
            )

        hidden_letters = sorted(set(self.word) - self.guessed_letters)
        revealed = self.rng.choice(hidden_letters)
        self.guessed_letters.add(revealed)
        self.hints_left -= 1
        self.hints_used += 1

        if self.is_won:
            return GuessResult(
                GuessOutcome.WIN,
                revealed,
                f"Hint revealed '{revealed}' — you completed the word: {self.word}!",
            )
        return GuessResult(
            GuessOutcome.CORRECT,
            revealed,
            f"Hint used! Revealed letter: '{revealed}' ({self.hints_left} left).",
        )

