// CONTROLLER (input side): turns keys and swipes into command names.
// The Python GameController decides what each command does.

const KEY_COMMANDS = {
  ArrowUp: "UP",
  ArrowDown: "DOWN",
  ArrowLeft: "LEFT",
  ArrowRight: "RIGHT",
  w: "UP",
  s: "DOWN",
  a: "LEFT",
  d: "RIGHT",
  k: "UP",
  j: "DOWN",
  h: "LEFT",
  l: "RIGHT",
  r: "RESTART",
};

const SWIPE_THRESHOLD = 20; // pixels

export function bindInput(swipeArea, send) {
  document.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) {
      return;
    }
    const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
    const command = KEY_COMMANDS[key];
    if (!command) {
      return;
    }
    event.preventDefault(); // stop the arrow keys from scrolling the page
    send(command);
  });

  // Pointer events cover touch screens, pens and mouse drags with one set of handlers.
  let start = null;
  swipeArea.addEventListener("pointerdown", (event) => {
    if (event.isPrimary) start = { x: event.clientX, y: event.clientY };
  });

  swipeArea.addEventListener("pointercancel", () => {
    start = null;
  });

  swipeArea.addEventListener("pointerup", (event) => {
    if (!start || !event.isPrimary) {
      return;
    }

    const dx = event.clientX - start.x;
    const dy = event.clientY - start.y;
    start = null;

    if (Math.max(Math.abs(dx), Math.abs(dy)) < SWIPE_THRESHOLD) {
      return; // a tap, not a swipe
    }

    if (Math.abs(dx) > Math.abs(dy)) {
      send(dx > 0 ? "RIGHT" : "LEFT");
    } else {
      send(dy > 0 ? "DOWN" : "UP");
    }
  });
}
