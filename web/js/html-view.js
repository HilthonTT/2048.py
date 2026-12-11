export class HtmlView {
  constructor(root, size) {
    this.size = size;
    this.gameContainer = root.querySelector(".game-container");
    this.tileContainer = root.querySelector(".tile-container");
    this.scoreContainer = root.querySelector(".score-container");
    this.bestContainer = root.querySelector(".best-container");
    this.messageContainer = root.querySelector(".game-message");
    this.intro = root.querySelector(".game-intro strong");

    this.gameContainer.style.setProperty("--n", size);
    this.buildGrid(root.querySelector(".grid-container"));
    this.pending = emptyPending();
  }

  onEvent(event) {
    switch (event.type) {
      case "GameStarted":
        this.pending = emptyPending();
        this.clearMessage();
        this.intro.textContent = `${event.state.target}!`;
        this.setScore(event.state.score);
        break;
      case "BoardMoved":
        this.pending.moves = event.moves;
        this.pending.merges = event.merges;
        break;
      case "TileSpawned":
        this.pending.spawned.push(event);
        break;
      case "ScoreChanged":
        this.setScore(event.score, event.delta);
        break;
      case "GameWon":
        this.showMessage(true);
        break;
      case "GameOver":
        this.showMessage(false);
        break;
      case "StateChanged":
        this.render(event.state);
        break;
    }
  }

  buildGrid(grid) {
    grid.replaceChildren();
    for (let i = 0; i < this.size * this.size; i++) {
      const cell = document.createElement("div");
      cell.className = "grid-cell";
      grid.appendChild(cell);
    }
  }

  render(state) {
    const pending = this.pending;
    this.pending = emptyPending();

    window.requestAnimationFrame(() => {
      this.tileContainer.replaceChildren();

      if (!pending.moves) {
        // New or loaded game: every tile simply appears.
        state.board.forEach((row, r) =>
          row.forEach((value, c) => {
            if (value) this.addTile(value, r, c, "tile-new");
          }),
        );
        return;
      }

      // 1. Put every tile where it was before the move...
      const sliding = pending.moves.map((move) => {
        const [r, c] = move.source;
        return [this.addTile(move.value, r, c), move.destination];
      });

      // 2. ...make the browser draw that position once...
      void this.tileContainer.offsetWidth;
      // 3. ...then give each tile its new position; CSS animates the slide.
      for (const [tile, [r, c]] of sliding) {
        placeTile(tile, r, c);
      }

      // Merged tiles pop up on top of the two tiles that slid together.
      for (const [[r, c], value] of pending.merges) {
        this.addTile(value, r, c, "tile-merged");
      }

      for (const spawn of pending.spawned) {
        const [r, c] = spawn.position;
        this.addTile(spawn.value, r, c, "tile-new");
      }
    });
  }

  addTile(value, row, col, extraClass = "") {
    const tile = document.createElement("div");
    const digits = Math.min(String(value).length, 5);
    tile.className = [
      "tile",
      value > 2048 ? "tile-super" : `tile-${value}`,
      digits >= 3 ? `tile-digits-${digits}` : "",
      extraClass,
    ].join(" ");

    const inner = document.createElement("div");
    inner.className = "tile-inner";
    inner.textContent = value;
    tile.appendChild(inner);

    placeTile(tile, row, col);
    this.tileContainer.appendChild(tile);
    return tile;
  }

  setScore(score, delta = 0) {
    this.scoreContainer.textContent = score;
    if (delta > 0) {
      const addition = document.createElement("div");
      addition.className = "score-addition";
      addition.textContent = `+${delta}`;
      this.scoreContainer.appendChild(addition);
    }
  }

  setBest(best) {
    this.bestContainer.textContent = best;
  }

  showMessage(won) {
    this.messageContainer.classList.add(won ? "game-won" : "game-over");
    this.messageContainer.querySelector("p").textContent = won
      ? "You win!"
      : "Game over!";
  }

  clearMessage() {
    this.messageContainer.classList.remove("game-won", "game-over");
  }
}

function emptyPending() {
  return { moves: null, merges: [], spawned: [] };
}

function placeTile(tile, row, col) {
  tile.style.setProperty("--row", row);
  tile.style.setProperty("--col", col);
}
