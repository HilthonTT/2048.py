from __future__ import annotations

import pygame

from game2048.model.events import BoardMoved, GameEvent, GameState, StateChanged, TileMove

BACKGROUND = (250, 248, 239)
BOARD = (187, 173, 160)
EMPTY = (205, 193, 180)
DARK_TEXT = (119, 110, 101)
LIGHT_TEXT = (249, 246, 242)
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

ANIMATION_MS = 110

class PygameView:
    def __init__(self, screen: pygame.Surface, tile_size: int = 100, gap: int = 12) -> None:
        self.screen = screen
        self.tile_size = tile_size
        self.gap = gap
        self.header = 90
        self.state: GameState | None = None
        self.previous_state: GameState | None = None
        self.moves: tuple[TileMove, ...] = ()
        self.animation_start = 0
        self.font_cache: dict[int, pygame.font.Font] = {}

    def on_event(self, event: GameEvent) -> None:
        if isinstance(event, BoardMoved):
            # Remember the moves so draw() can slide the tiles to their new place.
            self.moves = event.moves
            self.animation_start = pygame.time.get_ticks()
        elif isinstance(event, StateChanged):
            self.previous_state = self.state
            self.state = event.state

    def draw(self) -> None:
        if self.state is None:
            return
        state = self.state
        self.screen.fill(BACKGROUND)
        self._draw_header(state)

        board_px = state.size * (self.tile_size + self.gap) + self.gap
        board_rect = pygame.Rect(self.gap, self.header, board_px, board_px)
        pygame.draw.rect(self.screen, BOARD, board_rect, border_radius=8)
        for r in range(state.size):
            for c in range(state.size):
                pygame.draw.rect(self.screen, EMPTY, self._cell_rect(r, c), border_radius=6)

        progress = (pygame.time.get_ticks() - self.animation_start) / ANIMATION_MS
        if self.moves and progress < 1:
            for move in self.moves:
                (r1, c1), (r2, c2) = move.source, move.destination
                r = r1 + (r2 - r1) * progress
                c = c1 + (c2 - c1) * progress
                self._draw_tile(move.value, self._cell_rect(r, c))
        else:
            self.moves = ()
            for r, row in enumerate(state.board):
                for c, value in enumerate(row):
                    if value:
                        self._draw_tile(value, self._cell_rect(r, c))

        if state.over:
            self._draw_overlay("Game over!", "Press R to restart", board_rect)
    def _draw_header(self, state: GameState) -> None:
        title = self._font(48).render("2048", True, DARK_TEXT)
        self.screen.blit(title, (self.gap, 18))
        score = self._font(26).render(f"Score: {state.score}", True, DARK_TEXT)
        self.screen.blit(score, (self.screen.get_width() - score.get_width() - self.gap, 32))

    def _draw_tile(self, value: int, rect: pygame.Rect) -> None:
        pygame.draw.rect(self.screen, TILE_COLOURS.get(value, BIG_TILE), rect, border_radius=6)
        size = 44 if value < 100 else 38 if value < 1000 else 30
        colour = DARK_TEXT if value <= 4 else LIGHT_TEXT
        text = self._font(size).render(str(value), True, colour)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def _draw_overlay(self, title: str, subtitle: str, rect: pygame.Rect) -> None:
        overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
        overlay.fill((238, 228, 218, 180))
        self.screen.blit(overlay, rect.topleft)
        big = self._font(48).render(title, True, DARK_TEXT)
        small = self._font(24).render(subtitle, True, DARK_TEXT)
        self.screen.blit(big, big.get_rect(center=(rect.centerx, rect.centery - 20)))
        self.screen.blit(small, small.get_rect(center=(rect.centerx, rect.centery + 30)))

    def _cell_rect(self, row: float, col: float) -> pygame.Rect:
        step = self.tile_size + self.gap
        x = self.gap + self.gap + col * step
        y = self.header + self.gap + row * step
        return pygame.Rect(round(x), round(y), self.tile_size, self.tile_size)

    def _font(self, size: int) -> pygame.font.Font:
        if size not in self.font_cache:
            self.font_cache[size] = pygame.font.Font(None, size + 8)
        return self.font_cache[size]

    def window_size(self, board_size: int) -> tuple[int, int]:
        board_px = board_size * (self.tile_size + self.gap) + self.gap
        return board_px + 2 * self.gap, self.header + board_px + self.gap