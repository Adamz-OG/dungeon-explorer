"""Text shown to the player: the map, the status line and every message."""

from __future__ import annotations

from collections.abc import Mapping

from dungeon.dungeon_map import DungeonMap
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
from dungeon.game import Game, View
from dungeon.geometry import Position
from dungeon.rules import damage

EMPTY = "*"
PLAYER = "P"
TREASURE = "T"
KIT = "+"
TRAP = "X"
TRAIL = "."

WELCOME = "=== Dungeon explorer ===\nFind every treasure before your health runs out."
DIFFICULTY_PROMPT = "Difficulty (0: easy, 1: medium, 2: hard): "
MOVE_PROMPT = "Move (w: up, a: left, s: down, d: right, ?: hint, q: quit): "
BAD_KEY = "Only four moves: w (up), a (left), s (down), d (right)."
WALL = "A wall: you cannot leave the dungeon that way."
QUIT = "You leave the dungeon."


def draw(size: int, cells: Mapping[Position, str]) -> str:
    """Draw a framed ``size`` x ``size`` grid; missing cells are empty."""
    border = "+" + "-" * (2 * size + 1) + "+"
    columns = range(size)
    rows = [
        "| " + " ".join([cells.get((row, col), EMPTY) for col in columns]) + " |"
        for row in range(size)
    ]
    return "\n".join([border, *rows, border])


def visible_cells(view: View) -> dict[Position, str]:
    """Symbols the player can see: monsters, kits, visible treasures, player."""
    cells: dict[Position, str] = dict.fromkeys(view.treasures, TREASURE)
    cells.update(dict.fromkeys(view.kits, KIT))
    cells.update(view.monsters)
    cells[view.player] = PLAYER
    return cells


def all_symbols(game: Game) -> dict[Position, str]:
    """Every symbol, hidden treasures and traps included."""
    cells: dict[Position, str] = dict.fromkeys(game.traps, TRAP)
    cells.update(dict.fromkeys(game.treasures, TREASURE))
    cells.update(dict.fromkeys(game.kits, KIT))
    cells.update(game.monsters)
    cells[game.player] = PLAYER
    return cells


def render(view: View) -> str:
    """Draw the map as the player sees it."""
    return draw(view.size, visible_cells(view))


def render_all(game: Game) -> str:
    """Draw the map with everything revealed, hidden items included."""
    return draw(game.size, all_symbols(game))


def render_trail(game: Game) -> str:
    """Draw the revealed map with the trail of the player."""
    cells = dict.fromkeys(game.path, TRAIL)
    cells.update(all_symbols(game))
    return draw(game.size, cells)


def status_line(view: View) -> str:
    """Health, treasures left and turn number."""
    return (
        f"HP: {view.hp}  |  treasures left: {view.treasures_left}  |  turn {view.turn}"
    )


def describe(event: Event) -> str:
    """One sentence for an event."""
    match event:
        case TreasureFound(remaining=0):
            return "You found the last treasure!"
        case TreasureFound(remaining=left):
            return f"You found a treasure! ({left} left)"
        case Fight(symbol=symbol, damage=hit, monster_moved=True):
            return f"Monster {symbol} attacks you: you lose {hit} HP."
        case Fight(symbol=symbol, damage=hit):
            return f"You fight monster {symbol}: you lose {hit} HP."
        case KitUsed(heal=heal):
            return f"You use a medical kit: +{heal} HP."
        case TrapSprung():
            return "You stepped on a trap!"
        case TrapWarning(count=count):
            return f"Careful: {_plural(count, 'trap')} in the cells around you."
        case KitAppeared(position=cell):
            return f"A medical kit appeared at {_cell(cell)}."
        case MonsterAppeared(symbol=symbol, damage=hit, position=cell):
            return f"Monster {symbol} ({hit} damage) appeared at {_cell(cell)}."
        case GameOver(won=True):
            return "You collected every treasure. Victory!"
        case GameOver():
            return "You died... Game over."
    raise TypeError(f"not an event: {event!r}")  # pragma: no cover


def announce_monsters(dungeon: DungeonMap) -> list[str]:
    """One line per monster type at the start, as in the assignment."""
    lines = []
    for symbol, cells in dungeon.by_symbol().items():
        where = ", ".join(_cell(cell) for cell in cells)
        count = _plural(len(cells), "monster")
        lines.append(f"{count} {symbol} ({damage(symbol)} damage) at {where}")
    return lines


def _cell(cell: Position) -> str:
    return f"({cell[0]}, {cell[1]})"


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" + ("" if count == 1 else "s")
