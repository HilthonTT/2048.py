import { HtmlView } from "./html-view.js";
import { bindInput } from "./input.js";
import { SoundView } from "./sound.js";
import { GameStorage } from "./storage.js";

const PYODIDE_URL = "https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs";
const ENGINE_URL = "engine.zip";

const size = boardSizeFromUrl();
const storage = new GameStorage(size);
const view = new HtmlView(document, size);
const sound = new SoundView();
const loading = document.querySelector(".loading");

let game = null; // the Python WebGame object, once loaded
let waitingForKeepGoing = false; // the "You win!" message is showing

view.setBest(storage.best);

const soundButton = document.querySelector(".sound-button");
showSoundSetting();
soundButton.addEventListener("click", toggleSound);

// Audio may only start after the player interacts with the page.
for (const type of ["keydown", "pointerdown"]) {
  document.addEventListener(type, () => sound.unlock(), { capture: true });
}
document.addEventListener("keydown", (event) => {
  if (event.key.toLowerCase() === "m" && !event.altKey && !event.ctrlKey && !event.metaKey) {
    toggleSound();
  }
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
    const { loadPyodide } = await import(PYODIDE_URL);
    const pyodide = await loadPyodide();

    const response = await fetch(ENGINE_URL, { cache: "no-cache" });
    if (!response.ok) {
      throw new Error(
        `could not download ${ENGINE_URL} (HTTP ${response.status})`,
      );
    }

    pyodide.unpackArchive(await response.arrayBuffer(), "zip");

    const bridge = pyodide.pyimport("web_bridge");
    game = bridge.WebGame(onEngineEvent, size);
    resumeOrStartGame();
    loading.remove();
  } catch (error) {
    console.error(error);
    loading.classList.add("failed");
    loading.querySelector("span").textContent =
      `The game could not start: ${error.message}. Check your internet connection and reload the page.`;
  }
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

function toggleSound() {
  sound.toggleMute();
  showSoundSetting();
}

function showSoundSetting() {
  soundButton.textContent = sound.muted ? "Sound: off" : "Sound: on";
  soundButton.setAttribute("aria-pressed", String(!sound.muted));
}

function boardSizeFromUrl() {
  const requested = Number.parseInt(
    new URLSearchParams(location.search).get("size"),
    10,
  );
  return Number.isInteger(requested) ? Math.min(Math.max(requested, 3), 8) : 4;
}
