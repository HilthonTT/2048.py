from __future__ import annotations

import pygame

from game2048.model.events import (
    BoardMoved,
    GameEvent,
    GameStarted,
    GameState,
    GameWon,
    MoveUndone,
    Position,
    StateChanged,
    TileMove,
    TileSpawned,
)

BACKGROUND = (250, 248, 239)
BOARD = (187, 173, 160)
EMPTY = (205, 193, 180)
DARK_TEXT = (119, 110, 101)
LIGHT_TEXT = (249, 246, 242)
LABEL_TEXT = (238, 228, 218)
TILE_COLOURS = {
    2: (238, 228, 218),
    4: (237, 224, 200),
    8: (242, 177, 121),
    16: (245, 149, 99),
    32: (246, 124, 95),
    64: (246, 94, 59),
    128: (237, 207, 114),
    256: (237, 204, 97),
    512: (237, 200, 80),
    1024: (237, 197, 63),
    2048: (237, 194, 46),
}
BIG_TILE = (60, 58, 50)

SLIDE_MS = 110  # tiles slide to their new place
POP_MS = 120  # then new tiles grow in and merged tiles pulse
MIN_WIDTH = 420
HELP = "Arrows / WASD / drag: move   U: undo   R: restart   M: music   N: sounds   T: next track   Q: quit"
NOTICE_MS = 3000  # how long a notice (like the track name) replaces the help line


def _ease_out(t: float) -> float:
    return 1 - (1 - t) ** 3


class PygameView:
    """Observer that draws the game in a pygame window. Call draw() once per frame."""

    def __init__(self, screen: pygame.Surface, tile_size: int = 100, gap: int = 12) -> None:
        self.screen = screen
        self.tile_size = tile_size
        self.gap = gap
        self.header = 100
        self.footer = 34
        self.state: GameState | None = None
        self.moves: tuple[TileMove, ...] = ()
        self.merged: set[Position] = set()
        self.spawned: Position | None = None
        self.animation_start = -10_000
        self.show_win = False
        self.font_cache: dict[int, pygame.font.Font] = {}
        self.notice: str | None = None
        self.notice_until = 0

    # --- events -----------------------------------------------------------------

    def on_event(self, event: GameEvent) -> None:
        if isinstance(event, BoardMoved):
            # Remember the moves so draw() can slide the tiles to their new place.
            self.moves = event.moves
            self.merged = {position for position, _ in event.merges}
            self.spawned = None
            self.animation_start = pygame.time.get_ticks()
            self.show_win = False
        elif isinstance(event, TileSpawned):
            self.spawned = event.position
        elif isinstance(event, (GameStarted, MoveUndone)):
            # The board jumped to a new layout: a running animation no longer matches it.
            self._stop_animation()
            self.show_win = False
        elif isinstance(event, GameWon):
            self.show_win = True
        elif isinstance(event, StateChanged):
            self.state = event.state

    def _stop_animation(self) -> None:
        self.moves = ()
        self.merged = set()
        self.spawned = None
        self.animation_start = -10_000

    # --- layout -----------------------------------------------------------------

    def board_pixels(self, board_size: int) -> int:
        return board_size * (self.tile_size + self.gap) + self.gap

    def window_size(self, board_size: int) -> tuple[int, int]:
        board_px = self.board_pixels(board_size)
        width = max(board_px + 2 * self.gap, MIN_WIDTH)
        return width, self.header + board_px + self.footer

    def _board_rect(self, size: int) -> pygame.Rect:
        board_px = self.board_pixels(size)
        x = (self.screen.get_width() - board_px) // 2
        return pygame.Rect(x, self.header, board_px, board_px)

    def _cell_rect(self, board: pygame.Rect, row: float, col: float) -> pygame.Rect:
        step = self.tile_size + self.gap
        x = board.x + self.gap + col * step
        y = board.y + self.gap + row * step
        return pygame.Rect(round(x), round(y), self.tile_size, self.tile_size)

    def show_notice(self, text: str, ms: int = NOTICE_MS) -> None:
        """Show text in place of the help line for a few seconds."""
        self.notice = text
        self.notice_until = pygame.time.get_ticks() + ms

    # --- drawing ----------------------------------------------------------------

    def draw(self) -> None:
        if self.state is None:
            return
        state = self.state
        self.screen.fill(BACKGROUND)
        self._draw_header(state)

        board = self._board_rect(state.size)
        pygame.draw.rect(self.screen, BOARD, board, border_radius=8)
        for r in range(state.size):
            for c in range(state.size):
                pygame.draw.rect(self.screen, EMPTY, self._cell_rect(board, r, c), border_radius=6)

        elapsed = pygame.time.get_ticks() - self.animation_start
        if self.moves and elapsed < SLIDE_MS:
            progress = _ease_out(elapsed / SLIDE_MS)
            # Draw tiles that stay put first so moving tiles slide over them.
            for move in sorted(self.moves, key=lambda m: m.source != m.destination):
                (r1, c1), (r2, c2) = move.source, move.destination
                row_pos = r1 + (r2 - r1) * progress
                col_pos = c1 + (c2 - c1) * progress
                self._draw_tile(move.value, self._cell_rect(board, row_pos, col_pos))
        else:
            pop = (elapsed - SLIDE_MS) / POP_MS if self.moves else 1.0
            for r, row in enumerate(state.board):
                for c, value in enumerate(row):
                    if not value:
                        continue
                    rect = self._cell_rect(board, r, c)
                    if pop < 1 and (r, c) == self.spawned:
                        rect = self._scaled(rect, 0.3 + 0.7 * _ease_out(pop))
                    elif pop < 1 and (r, c) in self.merged:
                        rect = self._scaled(rect, 1 + 0.12 * (1 - abs(2 * pop - 1)))
                    self._draw_tile(value, rect)
            if pop >= 1:
                self._stop_animation()

        if state.over:
            hint = "R to restart, U to undo" if state.can_undo else "Press R to restart"
            self._draw_overlay("Game over!", hint, board, (238, 228, 218, 190), DARK_TEXT)
        elif self.show_win:
            self._draw_overlay(
                "You win!", "Keep going to beat your score", board, (237, 194, 46, 150), LIGHT_TEXT
            )

        footer = self.notice if self.notice and pygame.time.get_ticks() < self.notice_until else HELP
        help_text = self._fitted(footer, 18, self.screen.get_width() - 2 * self.gap, DARK_TEXT)
        help_centre = (self.screen.get_width() // 2, board.bottom + self.footer // 2)
        self.screen.blit(help_text, help_text.get_rect(center=help_centre))

    def _draw_header(self, state: GameState) -> None:
        title = self._font(64).render(str(state.target), True, DARK_TEXT)
        self.screen.blit(title, title.get_rect(midleft=(self.gap, self.header // 2)))
        right = self.screen.get_width() - self.gap
        for label, value in (("BEST", state.best_score), ("SCORE", state.score)):
            box = self._score_box(label, value, right)
            right = box.left - 8

    def _score_box(self, label: str, value: int, right: int) -> pygame.Rect:
        label_img = self._font(16).render(label, True, LABEL_TEXT)
        value_img = self._font(30).render(str(value), True, LIGHT_TEXT)
        width = max(label_img.get_width(), value_img.get_width()) + 28
        box = pygame.Rect(0, 0, max(width, 80), 58)
        box.midright = (right, self.header // 2)
        pygame.draw.rect(self.screen, BOARD, box, border_radius=6)
        self.screen.blit(label_img, label_img.get_rect(midtop=(box.centerx, box.top + 8)))
        self.screen.blit(value_img, value_img.get_rect(midbottom=(box.centerx, box.bottom - 6)))
        return box

    @staticmethod
    def _scaled(rect: pygame.Rect, factor: float) -> pygame.Rect:
        scaled = pygame.Rect(0, 0, round(rect.w * factor), round(rect.h * factor))
        scaled.center = rect.center
        return scaled

    def _draw_tile(self, value: int, rect: pygame.Rect) -> None:
        pygame.draw.rect(self.screen, TILE_COLOURS.get(value, BIG_TILE), rect, border_radius=6)
        digits = len(str(value))
        size = 48 if digits <= 2 else 40 if digits == 3 else 32 if digits == 4 else 26
        size = round(size * rect.w / self.tile_size)
        if size < 6:
            return
        colour = DARK_TEXT if value <= 4 else LIGHT_TEXT
        text = self._font(size).render(str(value), True, colour)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def _draw_overlay(
        self,
        title: str,
        subtitle: str,
        rect: pygame.Rect,
        fill: tuple[int, int, int, int],
        text_colour: tuple[int, int, int],
    ) -> None:
        overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(overlay, fill, overlay.get_rect(), border_radius=8)
        self.screen.blit(overlay, rect.topleft)
        big = self._fitted(title, 52, rect.w - 2 * self.gap, text_colour)
        small = self._fitted(subtitle, 24, rect.w - 2 * self.gap, text_colour)
        self.screen.blit(big, big.get_rect(center=(rect.centerx, rect.centery - 20)))
        self.screen.blit(small, small.get_rect(center=(rect.centerx, rect.centery + 30)))

    def _fitted(self, text: str, size: int, max_width: int, colour: tuple[int, int, int]) -> pygame.Surface:
        """Render text, shrinking the font until it fits in max_width."""
        image = self._font(size).render(text, True, colour)
        while image.get_width() > max_width and size > 10:
            size -= 2
            image = self._font(size).render(text, True, colour)
        return image

    def _font(self, size: int) -> pygame.font.Font:
        if size not in self.font_cache:
            self.font_cache[size] = pygame.font.Font(None, size + 8)
        return self.font_cache[size]
