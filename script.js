
"use strict";

// Word database
const words = [
    { word: "PYTHON", category: "Programming" },
    { word: "JAVASCRIPT", category: "Programming" },
    { word: "ALGORITHM", category: "Computer Science" },
    { word: "DATABASE", category: "Technology" },
    { word: "ARTIFICIAL", category: "Technology" },
    { word: "ELEPHANT", category: "Animals" },
    { word: "GIRAFFE", category: "Animals" },
    { word: "MOUNTAIN", category: "Nature" },
    { word: "RAINBOW", category: "Nature" },
    { word: "CRICKET", category: "Sports" }
];

const maxAttempts = 6;

let selectedWord = "";
let guessedLetters = new Set();
let attemptsLeft = maxAttempts;
let wins = 0;
let losses = 0;
let gameOver = false;

// DOM elements
const wordElement = document.getElementById("word");
const keyboardElement = document.getElementById("keyboard");
const messageElement = document.getElementById("message");
const categoryElement = document.getElementById("category");
const attemptsElement = document.getElementById("attempts");
const winsElement = document.getElementById("wins");
const lossesElement = document.getElementById("losses");
const newGameButton = document.getElementById("newGame");

const bodyParts = document.querySelectorAll(".body-part");

// Generate keyboard
function createKeyboard() {
    keyboardElement.innerHTML = "";

    for (let i = 65; i <= 90; i++) {
        const letter = String.fromCharCode(i);

        const button = document.createElement("button");

        button.textContent = letter;
        button.className = "key";
        button.type = "button";
        button.dataset.letter = letter;
        button.setAttribute("aria-label", `Guess ${letter}`);

        button.addEventListener("click", () => {
            handleGuess(letter);
        });

        keyboardElement.appendChild(button);
    }
}

// Start new game
function startGame() {

    const randomIndex = Math.floor(
        Math.random() * words.length
    );

    const selected = words[randomIndex];

    selectedWord = selected.word;

    guessedLetters.clear();

    attemptsLeft = maxAttempts;
    gameOver = false;

    categoryElement.textContent =
        `Category: ${selected.category}`;

    messageElement.textContent =
        "Guess a letter to begin!";

    updateStats();
    updateWord();
    resetDrawing();
    createKeyboard();
}

// Display hidden word
function updateWord() {

    wordElement.innerHTML = "";

    for (const letter of selectedWord) {

        const span = document.createElement("span");

        span.className = "letter";

        span.textContent =
            guessedLetters.has(letter) || gameOver
                ? letter
                : "";

        wordElement.appendChild(span);
    }
}

// Handle guesses
function handleGuess(letter) {

    if (gameOver || guessedLetters.has(letter)) {
        return;
    }

    guessedLetters.add(letter);

    const button = keyboardElement.querySelector(
        `[data-letter="${letter}"]`
    );

    if (button) {
        button.disabled = true;
    }

    if (selectedWord.includes(letter)) {

        button?.classList.add("correct");

        messageElement.textContent =
            "Correct guess! Keep going.";

    } else {

        button?.classList.add("wrong");

        attemptsLeft--;

        updateDrawing();

        messageElement.textContent =
            "Wrong guess! Try another letter.";
    }

    updateWord();
    updateStats();
    checkGameStatus();
}

// Update hangman drawing
function updateDrawing() {

    const mistakes = maxAttempts - attemptsLeft;

    for (let i = 0; i < bodyParts.length; i++) {

        bodyParts[i].classList.toggle(
            "visible",
            i < mistakes
        );
    }
}

// Reset drawing
function resetDrawing() {

    bodyParts.forEach(part => {
        part.classList.remove("visible");
    });
}

// Check win or lose
function checkGameStatus() {

    const won = [...selectedWord].every(
        letter => guessedLetters.has(letter)
    );

    if (won) {

        gameOver = true;
        wins++;

        messageElement.textContent =
            "🎉 Congratulations! You won!";

        finishGame();

    } else if (attemptsLeft <= 0) {

        gameOver = true;
        losses++;

        messageElement.textContent =
            `Game Over! The word was ${selectedWord}.`;

        finishGame();
    }

    updateStats();
}

// End game
function finishGame() {

    updateWord();

    const buttons = keyboardElement.querySelectorAll("button");

    buttons.forEach(button => {
        button.disabled = true;
    });
}

// Update score
function updateStats() {

    attemptsElement.textContent = attemptsLeft;
    winsElement.textContent = wins;
    lossesElement.textContent = losses;
}

// Physical keyboard support
document.addEventListener("keydown", event => {

    if (event.ctrlKey || event.altKey || event.metaKey) {
        return;
    }

    const letter = event.key.toUpperCase();

    if (/^[A-Z]$/.test(letter)) {
        handleGuess(letter);
    }
});

// New game button
newGameButton.addEventListener("click", startGame);

// Initialize game
startGame();
