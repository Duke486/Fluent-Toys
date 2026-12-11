"""Pure Python sliding-tile puzzle engine with guaranteed solvability."""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class SlidingPuzzle:
    """N x N sliding tile puzzle state machine.

    Tile IDs are `0 .. N*N - 1`, where `empty_tile = N*N - 1` represents the blank slot.
    `board[pos]` holds the tile ID currently occupying cell `pos`.
    """

    grid_size: int
    board: list[int] = field(init=False)
    moves: int = field(default=0, init=False)
    _history: list[tuple[int, int]] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        if self.grid_size < 2:
            raise ValueError("grid_size 必须 >= 2")
        self.reset()

    @property
    def total_tiles(self) -> int:
        return self.grid_size * self.grid_size

    @property
    def empty_tile(self) -> int:
        return self.total_tiles - 1

    @property
    def empty_index(self) -> int:
        return self.board.index(self.empty_tile)

    @property
    def can_undo(self) -> bool:
        return bool(self._history)

    def reset(self) -> None:
        """Reset the puzzle to the solved state."""
        self.board = list(range(self.total_tiles))
        self.moves = 0
        self._history.clear()

    def is_solved(self) -> bool:
        return self.board == list(range(self.total_tiles))

    def neighbors(self, index: int) -> list[int]:
        """Return valid orthogonal neighbor cell indices of `index`."""
        row, col = divmod(index, self.grid_size)
        result: list[int] = []
        if row > 0:
            result.append(index - self.grid_size)
        if row < self.grid_size - 1:
            result.append(index + self.grid_size)
        if col > 0:
            result.append(index - 1)
        if col < self.grid_size - 1:
            result.append(index + 1)
        return result

    def can_move(self, cell_index: int) -> bool:
        if not (0 <= cell_index < self.total_tiles):
            return False
        return cell_index in self.neighbors(self.empty_index)

    def move_tile(self, cell_index: int) -> bool:
        """Slide the tile at `cell_index` into the blank slot if adjacent."""
        if not self.can_move(cell_index):
            return False
        blank = self.empty_index
        self.board[cell_index], self.board[blank] = self.board[blank], self.board[cell_index]
        self._history.append((cell_index, blank))
        self.moves += 1
        return True

    def move_direction(self, direction: str) -> bool:
        """Move a tile into the blank slot by arrow direction ('up'|'down'|'left'|'right').

        For example, pressing 'up' slides the tile *below* the blank upward into the blank.
        """
        blank = self.empty_index
        row, col = divmod(blank, self.grid_size)
        deltas = {
            "up": (1, 0),
            "down": (-1, 0),
            "left": (0, 1),
            "right": (0, -1),
        }
        delta = deltas.get(direction)
        if delta is None:
            return False
        target_row, target_col = row + delta[0], col + delta[1]
        if 0 <= target_row < self.grid_size and 0 <= target_col < self.grid_size:
            return self.move_tile(target_row * self.grid_size + target_col)
        return False

    def undo(self) -> bool:
        """Revert the previous move if any."""
        if not self._history:
            return False
        cell_a, cell_b = self._history.pop()
        self.board[cell_a], self.board[cell_b] = self.board[cell_b], self.board[cell_a]
        self.moves = max(0, self.moves - 1)
        return True

    def shuffle(self, steps: int | None = None, rng: random.Random | None = None) -> None:
        """Produce a guaranteed solvable, non-solved board via valid random moves."""
        generator = rng or random.Random()
        step_count = steps if steps is not None else self.grid_size * self.grid_size * 15

        self.reset()
        blank = self.empty_index
        prev_blank = -1

        for _ in range(step_count):
            candidates = [n for n in self.neighbors(blank) if n != prev_blank]
            nxt = generator.choice(candidates)
            self.board[blank], self.board[nxt] = self.board[nxt], self.board[blank]
            prev_blank = blank
            blank = nxt

        # Ensure the board never accidentally lands back on the solved state.
        if self.is_solved():
            nxt = self.neighbors(blank)[0]
            self.board[blank], self.board[nxt] = self.board[nxt], self.board[blank]

        self.moves = 0
        self._history.clear()

    def is_solvable(self) -> bool:
        """Verify mathematical solvability via inversion count parity."""
        tiles = [t for t in self.board if t != self.empty_tile]
        inversions = 0
        for i in range(len(tiles)):
            for j in range(i + 1, len(tiles)):
                if tiles[i] > tiles[j]:
                    inversions += 1

        if self.grid_size % 2 == 1:
            return inversions % 2 == 0

        blank_row_from_bottom = self.grid_size - (self.empty_index // self.grid_size)
        return (inversions + blank_row_from_bottom) % 2 == 1
