"""What can happen during a turn, as plain data for the display and the tests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from dungeon.geometry import Position


@dataclass(frozen=True)
class TreasureFound:
    """The player picked up a treasure."""

    position: Position
    remaining: int


@dataclass(frozen=True)
class Fight:
    """The player and a monster met; the monster is gone."""

    symbol: str
    damage: int
    position: Position
    monster_moved: bool


@dataclass(frozen=True)
class KitUsed:
    """The player walked on a medical kit."""

    position: Position
    heal: int


@dataclass(frozen=True)
class TrapSprung:
    """The player walked on a hidden trap."""

    position: Position


@dataclass(frozen=True)
class TrapWarning:
    """Hidden traps lie in the cells around the player."""

    count: int


@dataclass(frozen=True)
class KitAppeared:
    """A medical kit appeared at the start of a turn."""

    position: Position


@dataclass(frozen=True)
class MonsterAppeared:
    """A new monster appeared at the start of a turn."""

    symbol: str
    damage: int
    position: Position


@dataclass(frozen=True)
class GameOver:
    """The game ended, won or lost."""

    won: bool


Event: TypeAlias = (
    TreasureFound
    | Fight
    | KitUsed
    | TrapSprung
    | TrapWarning
    | KitAppeared
    | MonsterAppeared
    | GameOver
)
