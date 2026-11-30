"""Map files: the size of the dungeon and where its monsters stand.

The format is the one of the assignment, so that any map written for it loads::

    Taille : 10
    Monstre A : 1,4 ; 8,6
    Monstre E : 5,5

Positions are ``row,column`` and several monsters of the same type are
separated by semicolons. Blank lines and spaces around the separators are
ignored.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from dungeon.geometry import Position, inside
from dungeon.rules import MIN_SIZE, MONSTER_SYMBOLS, START, damage

_SIZE_LINE = re.compile(r"Taille\s*:\s*(\d+)", re.IGNORECASE)
_MONSTER_LINE = re.compile(r"Monstre\s+(\S+)\s*:\s*(.*)", re.IGNORECASE)
_POSITION = re.compile(r"(\d+)\s*,\s*(\d+)")
_MAP_SUFFIX = ".txt"


class MapError(ValueError):
    """A map file that does not follow the format or the rules."""


@dataclass(frozen=True)
class DungeonMap:
    """A square dungeon and its starting monsters, sorted by position."""

    size: int
    monsters: tuple[tuple[Position, str], ...]
    name: str = ""

    def by_symbol(self) -> dict[str, list[Position]]:
        """Group the monster positions by type, types in alphabetical order."""
        groups: dict[str, list[Position]] = {}
        for position, symbol in sorted(self.monsters, key=lambda item: item[1]):
            groups.setdefault(symbol, []).append(position)
        return groups


def parse_map(text: str, name: str = "") -> DungeonMap:
    """Read a map from the text of a map file, or raise :class:`MapError`."""
    lines = [
        (number, line.strip())
        for number, line in enumerate(text.splitlines(), start=1)
        if line.strip()
    ]
    if not lines:
        raise MapError("the map is empty: it must start with 'Taille : <size>'")
    size = _parse_size(*lines[0])
    monsters: dict[Position, str] = {}
    seen: set[str] = set()
    for number, line in lines[1:]:
        symbol, positions = _parse_monster_line(number, line, size)
        if symbol in seen:
            raise MapError(f"line {number}: monster {symbol} is listed twice")
        seen.add(symbol)
        for position in positions:
            if position in monsters:
                raise MapError(f"line {number}: two monsters at {position}")
            monsters[position] = symbol
    return DungeonMap(size, tuple(sorted(monsters.items())), name)


def _parse_size(number: int, line: str) -> int:
    match = _SIZE_LINE.fullmatch(line)
    if match is None:
        raise MapError(f"line {number}: expected 'Taille : <size>', got {line!r}")
    size = int(match.group(1))
    if size < MIN_SIZE:
        raise MapError(
            f"line {number}: the dungeon must be at least {MIN_SIZE}x{MIN_SIZE}"
        )
    return size


def _parse_monster_line(
    number: int, line: str, size: int
) -> tuple[str, list[Position]]:
    match = _MONSTER_LINE.fullmatch(line)
    if match is None:
        raise MapError(
            f"line {number}: expected 'Monstre <A-J> : row,col ; row,col', got {line!r}"
        )
    symbol = match.group(1)
    if len(symbol) != 1 or symbol not in MONSTER_SYMBOLS:
        raise MapError(f"line {number}: unknown monster {symbol!r} (A to J)")
    parts = match.group(2).split(";")
    return symbol, [_parse_position(number, part, size) for part in parts]


def _parse_position(number: int, text: str, size: int) -> Position:
    match = _POSITION.fullmatch(text.strip())
    if match is None:
        raise MapError(f"line {number}: expected a position 'row,col', got {text!r}")
    position = int(match.group(1)), int(match.group(2))
    if not inside(position, size):
        raise MapError(f"line {number}: {position} is outside a {size}x{size} map")
    if position == START:
        raise MapError(f"line {number}: {START} is the entrance, not a monster cell")
    return position


def format_map(dungeon: DungeonMap) -> str:
    """Write a map in the file format; :func:`parse_map` reads it back."""
    lines = [f"Taille : {dungeon.size}"]
    for symbol, positions in dungeon.by_symbol().items():
        cells = " ; ".join(f"{row},{column}" for row, column in positions)
        lines.append(f"Monstre {symbol} : {cells}")
    return "\n".join(lines) + "\n"


def read_map(path: str | Path) -> DungeonMap:
    """Read a map file from disk."""
    file = Path(path)
    return parse_map(file.read_text(encoding="utf-8"), file.stem)


def bundled_names() -> list[str]:
    """Names of the maps shipped with the package, smallest first."""
    files = resources.files("dungeon").joinpath("maps").iterdir()
    names = [f.name[: -len(_MAP_SUFFIX)] for f in files if f.name.endswith(".txt")]
    return sorted(names, key=lambda name: (bundled_map(name).size, name))


def bundled_map(name: str) -> DungeonMap:
    """Load one of the maps shipped with the package."""
    file = resources.files("dungeon").joinpath("maps").joinpath(name + _MAP_SUFFIX)
    if not file.is_file():
        raise MapError(f"no bundled map named {name!r}")
    return parse_map(file.read_text(encoding="utf-8"), name)


def load_map(spec: str) -> DungeonMap:
    """Load a bundled map by name, or a map file by path."""
    if Path(spec).is_file():
        return read_map(spec)
    return bundled_map(spec)


def strongest(dungeon: DungeonMap) -> str | None:
    """Return the monster type that deals the most damage on the map."""
    symbols = {symbol for _, symbol in dungeon.monsters}
    return max(symbols, key=damage) if symbols else None
