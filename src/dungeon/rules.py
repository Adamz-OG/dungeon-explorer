"""Constants of the game: difficulty levels, monsters, health and items."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum

from dungeon.geometry import ALL_AROUND, ORTHOGONAL, Position

START: Position = (0, 0)
"""The player always enters the dungeon in the top-left corner."""

MIN_SIZE = 4
"""Smallest allowed side of the square dungeon."""

MONSTER_SYMBOLS = "ABCDEFGHIJ"
"""The ten monster types, from the weakest to the strongest."""

DAMAGE_PER_RANK = 3
"""A monster deals 3 times its rank in the alphabet (A = 3, J = 30)."""

KIT_HEAL = 5
"""Health points given back by a medical kit."""


class Difficulty(IntEnum):
    """The three levels, numbered as the player types them."""

    EASY = 0
    MEDIUM = 1
    HARD = 2

    @property
    def label(self) -> str:
        """Lower-case English name of the level."""
        return self.name.lower()


class MonsterMoves(Enum):
    """Which monsters move after the player, and where they may go."""

    NONE = ()
    STRONGEST_ORTHOGONAL = ORTHOGONAL
    ALL_AROUND = ALL_AROUND

    @property
    def offsets(self) -> tuple[Position, ...]:
        """Offsets of the cells a moving monster may step to."""
        offsets: tuple[Position, ...] = self.value
        return offsets


@dataclass(frozen=True)
class Rules:
    """Everything that changes from one difficulty level to another."""

    hp: int
    treasures: int
    treasures_visible: bool
    monster_moves: MonsterMoves
    traps: int = 0
    kit_every: int = 0
    monster_every: int = 0


RULES: dict[Difficulty, Rules] = {
    Difficulty.EASY: Rules(
        hp=100, treasures=3, treasures_visible=True, monster_moves=MonsterMoves.NONE
    ),
    Difficulty.MEDIUM: Rules(
        hp=20,
        treasures=6,
        treasures_visible=False,
        monster_moves=MonsterMoves.STRONGEST_ORTHOGONAL,
    ),
    Difficulty.HARD: Rules(
        hp=10,
        treasures=10,
        treasures_visible=False,
        monster_moves=MonsterMoves.ALL_AROUND,
        traps=3,
        kit_every=3,
        monster_every=5,
    ),
}


def damage(symbol: str) -> int:
    """Return the damage dealt by a monster of type ``symbol`` (``A`` to ``J``)."""
    if len(symbol) != 1 or symbol not in MONSTER_SYMBOLS:
        raise ValueError(f"unknown monster {symbol!r}: monsters are A to J")
    return DAMAGE_PER_RANK * (MONSTER_SYMBOLS.index(symbol) + 1)
