export class GameStorage {
  constructor(size) {
    this.prefix = `game2048:${size}x${size}:`;
  }

  get best() {
    return Number(this.#read("best")) || 0;
  }

  updateBest(score) {
    if (score > this.best) this.#write("best", String(score));
    return this.best;
  }

  loadGame() {
    try {
      return JSON.parse(this.#read("game"));
    } catch {
      return null;
    }
  }

  saveGame(state) {
    this.#write("game", JSON.stringify(state));
  }

  clearGame() {
    try {
      localStorage.removeItem(this.prefix + "game");
    } catch {
      /* storage unavailable */
    }
  }

  #read(key) {
    try {
      return localStorage.getItem(this.prefix + key);
    } catch {
      return null;
    }
  }

  #write(key, value) {
    try {
      localStorage.setItem(this.prefix + key, value);
    } catch {
      /* storage unavailable or full */
    }
  }
}
