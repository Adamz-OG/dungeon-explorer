"""Cells of a square grid, the four moves and the cells around a position."""

from __future__ import annotations

from enum import Enum
from functools import lru_cache

Position = tuple[int, int]
"""A cell as ``(row, column)``: ``(0, 0)`` is the top-left corner."""

ORTHOGONAL: tuple[Position, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
"""Offsets of the four cells that share a side with a cell."""

ALL_AROUND: tuple[Position, ...] = ORTHOGONAL + ((-1, -1), (-1, 1), (1, -1), (1, 1))
"""Offsets of the eight cells that touch a cell (sides and corners)."""


class Direction(Enum):
    """The four moves of the player, valued by their ``(row, column)`` offset."""

    UP = (-1, 0)
    DOWN = (1, 0)
    LEFT = (0, -1)
    RIGHT = (0, 1)

    @property
    def arrow(self) -> str:
        """One-character symbol of the move."""
        return _ARROWS[self]


_ARROWS = {
    Direction.UP: "↑",
    Direction.DOWN: "↓",
    Direction.LEFT: "←",
    Direction.RIGHT: "→",
}


def shift(position: Position, offset: Position) -> Position:
    """Return the cell reached from ``position`` by adding ``offset``."""
    return position[0] + offset[0], position[1] + offset[1]


def inside(position: Position, size: int) -> bool:
    """Tell whether ``position`` lies on a ``size`` x ``size`` grid."""
    row, column = position
    return 0 <= row < size and 0 <= column < size


def neighbors(
    position: Position, size: int, offsets: tuple[Position, ...]
) -> tuple[Position, ...]:
    """Return the cells around ``position`` that lie on the grid, in offset order.

    The answer comes from a table built once per grid size and set of offsets:
    monsters, warnings and the automatic player ask for it at every turn.
    """
    return _neighbor_table(size, offsets)[position]


@lru_cache(maxsize=32)
def _neighbor_table(
    size: int, offsets: tuple[Position, ...]
) -> dict[Position, tuple[Position, ...]]:
    table = {}
    for cell in all_cells(size):
        around = (shift(cell, offset) for offset in offsets)
        table[cell] = tuple(c for c in around if inside(c, size))
    return table


def all_cells(size: int) -> list[Position]:
    """Return every cell of the grid, row by row."""
    return [(row, column) for row in range(size) for column in range(size)]
