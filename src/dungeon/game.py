"""The game itself: state, turns and rules, without any input or output.

Every random choice goes through one :class:`random.Random` built from the
seed, always in the same order, so a seed and a list of moves replay a game
exactly.
"""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from functools import cached_property

from dungeon.dungeon_map import DungeonMap, strongest
from dungeon.events import (
    Event,
    Fight,
    GameOver,
    KitAppeared,
    KitUsed,
    MonsterAppeared,
    TrapSprung,
    TrapWarning,
    TreasureFound,
)
from dungeon.geometry import (
    ALL_AROUND,
    Direction,
    Position,
    all_cells,
    inside,
    neighbors,
    shift,
)
from dungeon.rules import (
    KIT_HEAL,
    MONSTER_SYMBOLS,
    RULES,
    START,
    Difficulty,
    MonsterMoves,
    damage,
)


class Status(Enum):
    """Where the game stands."""

    PLAYING = "playing"
    WON = "won"
    LOST = "lost"


class GameError(Exception):
    """A game that cannot be created, or a move that cannot be played."""


@dataclass(frozen=True)
class View:
    """What the player knows: no hidden treasure, no trap position."""

    size: int
    player: Position
    hp: int
    turn: int
    status: Status
    treasures_left: int
    monsters: Mapping[Position, str]
    kits: frozenset[Position]
    treasures: frozenset[Position]
    nearby_traps: int
    mobile: frozenset[str]
    monster_reach: tuple[Position, ...]

    @cached_property
    def threats(self) -> dict[Position, int]:
        """Map each cell a moving monster could step on to the worst damage there."""
        worst: dict[Position, int] = {}
        for position, symbol in self.monsters.items():
            if symbol in self.mobile:
                hit = damage(symbol)
                for cell in neighbors(position, self.size, self.monster_reach):
                    worst[cell] = max(hit, worst.get(cell, 0))
        return worst

    def legal_moves(self) -> list[Direction]:
        """Return the moves that keep the player inside the dungeon."""
        moves = [(d, shift(self.player, d.value)) for d in Direction]
        return [d for d, cell in moves if inside(cell, self.size)]


class Game:
    """A game in progress on a map, at a difficulty level, from a seed."""

    def __init__(self, dungeon: DungeonMap, difficulty: Difficulty, seed: int) -> None:
        """Place the treasures and traps and get the first turn ready."""
        self.dungeon = dungeon
        self.size = dungeon.size
        self.difficulty = difficulty
        self.rules = RULES[difficulty]
        self.seed = seed
        self._rng = random.Random(seed)
        self.player: Position = START
        self.hp = self.rules.hp
        self.turn = 0
        self.status = Status.PLAYING
        self.monsters: dict[Position, str] = dict(dungeon.monsters)
        self.mobile = self._mobile_symbols()
        self.treasures: set[Position] = set()
        self.traps: set[Position] = set()
        self.kits: set[Position] = set()
        self._place_items()
        self.path: list[Position] = [START]
        self.log: list[Event] = self._begin_turn()

    # ------------------------------------------------------------ setup
    def _mobile_symbols(self) -> frozenset[str]:
        moves = self.rules.monster_moves
        if moves is MonsterMoves.ALL_AROUND:
            return frozenset(MONSTER_SYMBOLS)
        top = strongest(self.dungeon)
        if moves is MonsterMoves.STRONGEST_ORTHOGONAL and top is not None:
            return frozenset({top})
        return frozenset()

    def _place_items(self) -> None:
        free = self.free_cells()
        needed = self.rules.treasures + self.rules.traps
        if len(free) < needed:
            raise GameError(
                f"this map has {len(free)} free cells, the {self.difficulty.label} "
                f"level needs {needed} (treasures and traps)"
            )
        chosen = self._rng.sample(free, needed)
        cut = self.rules.treasures
        self.treasures = set(chosen[:cut])
        self.traps = set(chosen[cut:])

    # ---------------------------------------------------------- queries
    @property
    def finished(self) -> bool:
        """Tell whether the game is won or lost."""
        return self.status is not Status.PLAYING

    def is_free(self, cell: Position) -> bool:
        """Tell whether a cell holds nothing, not even the player."""
        return cell != self.player and not (
            cell in self.monsters
            or cell in self.treasures
            or cell in self.traps
            or cell in self.kits
        )

    def free_cells(self) -> list[Position]:
        """Return every free cell, row by row."""
        return [cell for cell in all_cells(self.size) if self.is_free(cell)]

    def can_move(self, direction: Direction) -> bool:
        """Tell whether the player may play ``direction`` now."""
        return not self.finished and inside(
            shift(self.player, direction.value), self.size
        )

    def legal_moves(self) -> list[Direction]:
        """Return the moves that keep the player inside the dungeon."""
        return [direction for direction in Direction if self.can_move(direction)]

    def nearby_traps(self) -> int:
        """Count the traps in the eight cells around the player."""
        around = neighbors(self.player, self.size, ALL_AROUND)
        return sum(cell in self.traps for cell in around)

    def view(self) -> View:
        """Return what the player can see now."""
        visible = self.rules.treasures_visible
        return View(
            size=self.size,
            player=self.player,
            hp=self.hp,
            turn=self.turn,
            status=self.status,
            treasures_left=len(self.treasures),
            monsters=dict(self.monsters),
            kits=frozenset(self.kits),
            treasures=frozenset(self.treasures) if visible else frozenset(),
            nearby_traps=self.nearby_traps(),
            mobile=self.mobile,
            monster_reach=self.rules.monster_moves.offsets,
        )

    # ------------------------------------------------------------ turns
    def move(self, direction: Direction) -> list[Event]:
        """Play one turn: the player moves, then the monsters, then new items."""
        if not self.can_move(direction):
            raise GameError(self._refusal(direction))
        self.player = shift(self.player, direction.value)
        self.path.append(self.player)
        self.turn += 1
        events = self._enter_cell()
        if not self.finished:
            events += self._warn_about_traps()
            events += self._move_monsters()
        if not self.finished:
            events += self._begin_turn()
        self.log += events
        return events

    def _refusal(self, direction: Direction) -> str:
        if self.finished:
            return f"the game is over ({self.status.value})"
        return f"moving {direction.name.lower()} would leave the dungeon"

    def _enter_cell(self) -> list[Event]:
        cell = self.player
        if cell in self.treasures:
            self.treasures.remove(cell)
            found = TreasureFound(cell, len(self.treasures))
            if self.treasures:
                return [found]
            return [found, *self._end(won=True)]
        if cell in self.monsters:
            return self._fight(self.monsters.pop(cell), cell, monster_moved=False)
        if cell in self.kits:
            self.kits.remove(cell)
            self.hp += KIT_HEAL
            return [KitUsed(cell, KIT_HEAL)]
        if cell in self.traps:
            self.hp = 0
            return [TrapSprung(cell), *self._end(won=False)]
        return []

    def _fight(self, symbol: str, cell: Position, monster_moved: bool) -> list[Event]:
        hit = damage(symbol)
        self.hp = max(0, self.hp - hit)
        fight = Fight(symbol, hit, cell, monster_moved)
        return [fight, *self._end(won=False)] if self.hp == 0 else [fight]

    def _end(self, won: bool) -> list[Event]:
        self.status = Status.WON if won else Status.LOST
        return [GameOver(won)]

    def _warn_about_traps(self) -> list[Event]:
        count = self.nearby_traps()
        return [TrapWarning(count)] if count else []

    def _move_monsters(self) -> list[Event]:
        events: list[Event] = []
        offsets = self.rules.monster_moves.offsets
        for position, symbol in sorted(self.monsters.items()):
            if symbol not in self.mobile:
                continue
            options = [
                cell
                for cell in neighbors(position, self.size, offsets)
                if cell == self.player or self.is_free(cell)
            ]
            if not options:
                continue
            target = self._rng.choice(options)
            del self.monsters[position]
            if target != self.player:
                self.monsters[target] = symbol
                continue
            events += self._fight(symbol, target, monster_moved=True)
            if self.finished:
                break
        return events

    def _begin_turn(self) -> list[Event]:
        number = self.turn + 1
        events: list[Event] = []
        if _every(number, self.rules.kit_every):
            events += self._spawn_kit()
        if _every(number, self.rules.monster_every):
            events += self._spawn_monster()
        return events

    def _spawn_kit(self) -> list[Event]:
        free = self.free_cells()
        if not free:
            return []
        cell = self._rng.choice(free)
        self.kits.add(cell)
        return [KitAppeared(cell)]

    def _spawn_monster(self) -> list[Event]:
        free = self.free_cells()
        if not free:
            return []
        symbol = self._rng.choice(MONSTER_SYMBOLS)
        cell = self._rng.choice(free)
        self.monsters[cell] = symbol
        return [MonsterAppeared(symbol, damage(symbol), cell)]


def _every(number: int, period: int) -> bool:
    return period > 0 and number % period == 0
