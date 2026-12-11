import { HtmlView } from "./html-view.js";
import { bindInput } from "./input.js";
import { SoundView } from "./sound.js";
import { GameStorage } from "./storage.js";

const PYODIDE_URL = "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs";
const ENGINE_URL = "engine.zip";

const params = new URLSearchParams(location.search);
const size = boardSizeFromUrl();
const target = targetFromUrl();
const storage = new GameStorage(size);
const view = new HtmlView(document, size);
const sound = new SoundView();
const loading = document.querySelector(".loading");

let game = null; // the Python WebGame object, once loaded
let waitingForKeepGoing = false; // the "You win!" message is showing

view.setBest(storage.best);
document.querySelector(".game-intro strong").textContent = `${target}!`;

const musicButton = document.querySelector(".music-button");
const effectsButton = document.querySelector(".sound-button");
const nowPlaying = document.querySelector(".now-playing");
sound.onTrack = (title) => {
  nowPlaying.querySelector(".track-title").textContent = title;
  nowPlaying.hidden = sound.musicMuted;
};
document.querySelector(".next-track-button").addEventListener("click", () => sound.nextTrack());
showSoundSettings();
musicButton.addEventListener("click", toggleMusic);
effectsButton.addEventListener("click", toggleEffects);

// Audio may only start after the player interacts with the page.
for (const type of ["keydown", "pointerdown"]) {
  document.addEventListener(type, () => sound.unlock(), { capture: true });
}
document.addEventListener("keydown", (event) => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  const key = event.key.toLowerCase();
  if (key === "m") toggleMusic();
  else if (key === "n") toggleEffects();
  else if (key === "t") sound.nextTrack();
});
bindInput(document.querySelector(".game-container"), sendCommand);

document
  .querySelector(".restart-button")
  .addEventListener("click", () => sendCommand("RESTART"));

document
  .querySelector(".retry-button")
  .addEventListener("click", () => sendCommand("RESTART"));

document.querySelector(".keep-playing-button").addEventListener("click", () => {
  waitingForKeepGoing = false;
  view.clearMessage();
});

start();

async function start() {
  try {
    showStep(0, "Downloading Python");
    const { loadPyodide } = await import(PYODIDE_URL);
    const pyodide = await loadPyodide();

    showStep(1, "Downloading the game");
    const response = await fetch(ENGINE_URL, { cache: "no-cache" });
    if (!response.ok) {
      throw new Error(
        `could not download ${ENGINE_URL} (HTTP ${response.status})`,
      );
    }

    showStep(2, "Starting the game");
    pyodide.unpackArchive(await response.arrayBuffer(), "zip");

    const bridge = pyodide.pyimport("web_bridge");
    game = bridge.WebGame(onEngineEvent, size, target);
    resumeOrStartGame();
    loading.remove();
    registerServiceWorker(); // after start-up, so it doesn't compete for bandwidth
  } catch (error) {
    console.error(error);
    loading.classList.add("failed");
    loading.querySelector("span").textContent =
      `The game could not start: ${error.message}. Check your internet connection and reload the page.`;
  }
}

// The loading screen: which of the three steps is running.
function showStep(done, text) {
  loading.querySelector("progress").value = done;
  loading.querySelector("span").textContent = `${text}\u2026 (${done + 1}/3)`;
}

// Caches the site and Python for fast, offline repeat visits (see sw.js).
function registerServiceWorker() {
  if (!("serviceWorker" in navigator)) return;
  navigator.serviceWorker.register("sw.js").catch((error) => {
    console.warn("Offline support is unavailable:", error);
  });
}

function resumeOrStartGame() {
  const saved = storage.loadGame();
  if (saved) {
    try {
      game.load(JSON.stringify(saved));
      return;
    } catch (error) {
      console.warn(
        "Saved game could not be loaded, starting a new one.",
        error,
      );
      storage.clearGame();
    }
  }
  game.start();
}

function sendCommand(command) {
  if (!game) {
    return; // engine still loading
  }
  if (command === "RESTART") {
    waitingForKeepGoing = false;
  } else if (waitingForKeepGoing) {
    return; // the player must choose "Keep going" or "Try again" first
  }
  game.command(command);
}

// Called by Python (through the web bridge) for every engine event.
function onEngineEvent(json) {
  const event = JSON.parse(json);
  view.onEvent(event);
  sound.onEvent(event);

  if (event.type === "GameWon") {
    waitingForKeepGoing = true;
  } else if (event.type === "StateChanged") {
    const { board, score, over } = event.state;
    view.setBest(storage.updateBest(score));
    if (over) storage.clearGame();
    else storage.saveGame({ board, score });
  }
}

function toggleMusic() {
  sound.toggleMusic();
  showSoundSettings();
}

function toggleEffects() {
  sound.toggleEffects();
  showSoundSettings();
}

function showSoundSettings() {
  if (sound.musicMuted) nowPlaying.hidden = true; // shown again when a track starts
  showToggle(musicButton, !sound.musicMuted, "Music");
  showToggle(effectsButton, !sound.effectsMuted, "Sound effects");
}

// aria-pressed tells screen readers the state; the "off" class strikes the label through.
function showToggle(button, on, what) {
  button.setAttribute("aria-pressed", String(on));
  button.classList.toggle("off", !on);
  button.title = `${what} ${on ? "on" : "off"} (${button === musicButton ? "M" : "N"})`;
}

// The same limits as the command line: 2 to 8.
function boardSizeFromUrl() {
  const requested = Number.parseInt(params.get("size"), 10);
  return Number.isInteger(requested) ? Math.min(Math.max(requested, 2), 8) : 4;
}

// The tile needed to win: a power of two of at least 4, as with --target.
function targetFromUrl() {
  const requested = Number.parseInt(params.get("target"), 10);
  const valid =
    Number.isSafeInteger(requested) &&
    requested >= 4 &&
    (requested & (requested - 1)) === 0 &&
    requested <= 2 ** 30;
  return valid ? requested : 2048;
}
