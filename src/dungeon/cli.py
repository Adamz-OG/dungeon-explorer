"""Command line: ``dungeon play | auto | stats | maps``."""

from __future__ import annotations

import argparse
import random
import sys
import time
from collections.abc import Sequence

from dungeon.autoplayer import AutoPlayer, RandomWalker
from dungeon.dungeon_map import DungeonMap, MapError, bundled_names, load_map
from dungeon.game import Game, GameError, Status
from dungeon.play import play
from dungeon.rules import Difficulty
from dungeon.simulate import TURNS_PER_CELL, outcome_of, run_games, summarize
from dungeon.text import (
    DIFFICULTY_PROMPT,
    WELCOME,
    announce_monsters,
    describe,
    render_all,
    render_trail,
)

DEFAULT_MAP = "crypt"
EXIT_CODES = {Status.WON: 0, Status.LOST: 1, Status.PLAYING: 2}


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return the exit code."""
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        code: int = args.run(args)
    except (MapError, GameError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return code


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dungeon", description="Dungeon exploration game for the terminal."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    play_cmd = commands.add_parser("play", help="play a game")
    _game_options(play_cmd)
    play_cmd.set_defaults(run=_play)
    auto = commands.add_parser("auto", help="watch the automatic player")
    _game_options(auto)
    auto.add_argument("--quiet", action="store_true", help="only print the result")
    auto.set_defaults(run=_auto)
    stats = commands.add_parser("stats", help="win rate of an automatic player")
    stats.add_argument("--map", default=DEFAULT_MAP, help="map name or file")
    stats.add_argument("--difficulty", type=int, choices=(0, 1, 2))
    stats.add_argument("--games", type=int, default=1000, help="games per level")
    stats.add_argument("--player", choices=("auto", "random"), default="auto")
    stats.set_defaults(run=_stats)
    maps = commands.add_parser("maps", help="list the bundled maps")
    maps.set_defaults(run=_maps)
    return parser


def _game_options(command: argparse.ArgumentParser) -> None:
    command.add_argument("--map", default=DEFAULT_MAP, help="map name or file")
    command.add_argument("--difficulty", type=int, choices=(0, 1, 2))
    command.add_argument("--seed", type=int, help="replay a game (default: random)")


def _new_game(dungeon: DungeonMap, difficulty: Difficulty, seed: int | None) -> Game:
    if seed is None:
        seed = random.randrange(1_000_000)
    game = Game(dungeon, difficulty, seed)
    print(f"map {game.dungeon.name}, {difficulty.label}, seed {seed}")
    for line in announce_monsters(game.dungeon):
        print(line)
    return game


def _read(prompt: str) -> str:
    try:
        return input(prompt)
    except EOFError:
        return "q"


def _ask_difficulty() -> Difficulty | None:
    while True:
        answer = _read(DIFFICULTY_PROMPT).strip()
        if answer == "q":
            return None
        if answer in ("0", "1", "2"):
            return Difficulty(int(answer))


def _play(args: argparse.Namespace) -> int:
    print(WELCOME)
    dungeon = load_map(args.map)
    if args.difficulty is not None:
        difficulty: Difficulty | None = Difficulty(args.difficulty)
    else:
        difficulty = _ask_difficulty()
    if difficulty is None:
        return EXIT_CODES[Status.PLAYING]
    status = play(_new_game(dungeon, difficulty, args.seed), _read, print)
    return EXIT_CODES[status]


def _auto(args: argparse.Namespace) -> int:
    difficulty = Difficulty(args.difficulty if args.difficulty is not None else 0)
    game = _new_game(load_map(args.map), difficulty, args.seed)
    player = AutoPlayer()
    if not args.quiet:
        print(render_all(game))
    while not game.finished and game.turn < TURNS_PER_CELL * game.size**2:
        direction = player.choose(game.view())
        events = game.move(direction)
        if not args.quiet:
            details = " ".join(describe(event) for event in events)
            print(f"turn {game.turn:3}  {direction.arrow}  {game.player}  {details}")
    outcome = outcome_of(game)
    print(render_trail(game))
    print(f"{outcome.turns} moves, {outcome.hp} HP left, {game.status.value}")
    return EXIT_CODES[game.status] if game.finished else 1


def _stats(args: argparse.Namespace) -> int:
    dungeon = load_map(args.map)
    levels = (
        [Difficulty(args.difficulty)]
        if args.difficulty is not None
        else list(Difficulty)
    )
    print(f"map {dungeon.name} ({dungeon.size}x{dungeon.size}), {args.player} player")
    print("level    games   won   win rate   mean moves   monster  trap  unfinished")
    for level in levels:
        print(_stats_line(dungeon, level, args))
    return 0


def _stats_line(
    dungeon: DungeonMap, level: Difficulty, args: argparse.Namespace
) -> str:
    def make(seed: int) -> AutoPlayer | RandomWalker:
        return AutoPlayer() if args.player == "auto" else RandomWalker(seed)

    start = time.perf_counter()
    summary = summarize(run_games(dungeon, level, range(args.games), make))
    seconds = time.perf_counter() - start
    return (
        f"{level.label:<7} {summary.games:6} {summary.wins:5} "
        f"{100 * summary.win_rate:9.1f} % {summary.mean_turns:11.1f}  "
        f"{summary.killed_by_monster:8} {summary.killed_by_trap:5} "
        f"{summary.unfinished:11}   ({seconds:.1f} s)"
    )


def _maps(args: argparse.Namespace) -> int:
    for name in bundled_names():
        dungeon = load_map(name)
        size = f"{dungeon.size}x{dungeon.size}"
        print(f"{name:<10} {size:>5}  {len(dungeon.monsters)} monsters")
    return 0
