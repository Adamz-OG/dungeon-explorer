"""Dungeon exploration game: engine, automatic player and terminal interface."""

from dungeon.autoplayer import AutoPlayer, RandomWalker, first_step
from dungeon.dungeon_map import (
    DungeonMap,
    MapError,
    bundled_map,
    bundled_names,
    format_map,
    load_map,
    parse_map,
    read_map,
)
from dungeon.game import Game, GameError, Status, View
from dungeon.geometry import Direction, Position
from dungeon.rules import RULES, Difficulty, damage
from dungeon.simulate import Outcome, Summary, play_out, run_games, summarize

__all__ = [
    "RULES",
    "AutoPlayer",
    "Difficulty",
    "Direction",
    "DungeonMap",
    "Game",
    "GameError",
    "MapError",
    "Outcome",
    "Position",
    "RandomWalker",
    "Status",
    "Summary",
    "View",
    "bundled_map",
    "bundled_names",
    "damage",
    "first_step",
    "format_map",
    "load_map",
    "parse_map",
    "play_out",
    "read_map",
    "run_games",
    "summarize",
]

__version__ = "1.0.0"
