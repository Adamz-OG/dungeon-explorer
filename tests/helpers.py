"""Build games from small pictures, so that each test shows its situation."""

from __future__ import annotations

from dungeon.dungeon_map import DungeonMap
from dungeon.game import Game
from dungeon.geometry import Position
from dungeon.rules import MONSTER_SYMBOLS, Difficulty


def make_game(
    picture: str, difficulty: Difficulty = Difficulty.EASY, seed: int = 0
) -> Game:
    """Create a game, then put every item where the picture says.

    Legend: ``P`` player, ``T`` treasure, ``X`` trap, ``+`` medical kit,
    ``A`` to ``J`` monsters, ``.`` empty. The random generator keeps the
    state reached after the normal placement, so moves stay reproducible.
    """
    rows = [row.split() for row in picture.strip().splitlines()]
    cells = {
        (r, c): symbol for r, row in enumerate(rows) for c, symbol in enumerate(row)
    }
    monsters = tuple(
        sorted((cell, s) for cell, s in cells.items() if s in MONSTER_SYMBOLS)
    )
    game = Game(DungeonMap(len(rows), monsters, "test"), difficulty, seed)
    game.treasures = _where(cells, "T")
    game.traps = _where(cells, "X")
    game.kits = _where(cells, "+")
    game.player = next(iter(_where(cells, "P")))
    game.path = [game.player]
    return game


def _where(cells: dict[Position, str], symbol: str) -> set[Position]:
    return {cell for cell, s in cells.items() if s == symbol}


def occupied(game: Game) -> list[Position]:
    """Every cell holding something, with repeats if two things overlap."""
    return [
        *game.monsters,
        *game.treasures,
        *game.traps,
        *game.kits,
    ]
