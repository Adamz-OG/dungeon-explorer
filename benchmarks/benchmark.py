"""Measure the automatic player and the speed of the engine.

    python benchmarks/benchmark.py                   # full run (a few minutes)
    python benchmarks/benchmark.py --games 1000      # quicker
    python benchmarks/benchmark.py --json results.json

Every game is seeded (seeds 0 to games - 1): two runs play exactly the same
games, only the times depend on the machine.
"""

from __future__ import annotations

import argparse
import io
import json
import platform
import random
import statistics
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dungeon import (  # noqa: E402
    AutoPlayer,
    Difficulty,
    DungeonMap,
    Game,
    RandomWalker,
    bundled_map,
    bundled_names,
    run_games,
    summarize,
)
from dungeon.autoplayer import Player  # noqa: E402
from dungeon.simulate import Outcome  # noqa: E402
from dungeon.text import render, status_line  # noqa: E402

MAIN_MAP = "crypt"
PLAYERS: dict[str, Callable[[int], Player]] = {
    "auto": lambda seed: AutoPlayer(),
    "random": lambda seed: RandomWalker(seed),
}


def results(dungeon: DungeonMap, player: str, games: int) -> list[dict[str, Any]]:
    """Play ``games`` seeded games per level and summarise them."""
    rows = []
    for level in Difficulty:
        start = time.perf_counter()
        outcomes = run_games(dungeon, level, range(games), PLAYERS[player])
        seconds = time.perf_counter() - start
        rows.append(_row(dungeon, level, player, outcomes, seconds))
        print(_line(rows[-1]), flush=True)
    return rows


def _row(
    dungeon: DungeonMap,
    level: Difficulty,
    player: str,
    outcomes: list[Outcome],
    seconds: float,
) -> dict[str, Any]:
    summary = summarize(outcomes)
    lost = [o for o in outcomes if o.finished and not o.won]
    return {
        "map": dungeon.name,
        "size": dungeon.size,
        "level": level.label,
        "player": player,
        "games": summary.games,
        "wins": summary.wins,
        "win_rate": summary.win_rate,
        "mean_turns": summary.mean_turns,
        "median_turns": summary.median_turns,
        "killed_by_monster": summary.killed_by_monster,
        "killed_by_trap": summary.killed_by_trap,
        "unfinished": summary.unfinished,
        "mean_turns_lost": statistics.mean(o.turns for o in lost) if lost else 0.0,
        "mean_fights": statistics.mean(o.fights for o in outcomes),
        "mean_kits": statistics.mean(o.kits_used for o in outcomes),
        "seconds": seconds,
    }


def _line(row: dict[str, Any]) -> str:
    return (
        f"{row['map']:<10} {row['level']:<7} {row['player']:<7} "
        f"{row['games']:6} games  win {100 * row['win_rate']:5.1f} %  "
        f"moves {row['mean_turns']:6.1f}  monster {row['killed_by_monster']:5}  "
        f"trap {row['killed_by_trap']:4}  unfinished {row['unfinished']:3}  "
        f"{row['seconds']:6.1f} s"
    )


def turn_times(dungeon: DungeonMap, level: Difficulty, turns: int) -> dict[str, float]:
    """Mean time of a move, with and without drawing the map (microseconds)."""
    bare, shown = [], []
    seed = 0
    while len(bare) < turns:
        game, walker = Game(dungeon, level, seed), RandomWalker(seed)
        screen = io.StringIO()
        while not game.finished and len(bare) < turns:
            direction = walker.choose(game.view())
            start = time.perf_counter_ns()
            game.move(direction)
            middle = time.perf_counter_ns()
            view = game.view()
            screen.write(render(view) + "\n" + status_line(view) + "\n")
            end = time.perf_counter_ns()
            bare.append(middle - start)
            shown.append(end - start)
        seed += 1
    return {
        "move_us": statistics.mean(bare) / 1000,
        "turn_with_display_us": statistics.mean(shown) / 1000,
    }


def decision_time(dungeon: DungeonMap, level: Difficulty, games: int) -> float:
    """Mean time of one choice of the automatic player (microseconds)."""
    spent, count = 0, 0
    for seed in range(games):
        game, bot = Game(dungeon, level, seed), AutoPlayer()
        while not game.finished and game.turn < 10 * dungeon.size**2:
            view = game.view()
            start = time.perf_counter_ns()
            direction = bot.choose(view)
            spent += time.perf_counter_ns() - start
            count += 1
            game.move(direction)
    return spent / count / 1000


def replay_check(dungeon: DungeonMap, games: int) -> bool:
    """Replay seeded games move by move and compare the event logs."""
    for seed in range(games):
        for level in Difficulty:
            first, bot = Game(dungeon, level, seed), AutoPlayer()
            moves = []
            while not first.finished and first.turn < 1000:
                moves.append(bot.choose(first.view()))
                first.move(moves[-1])
            again = Game(dungeon, level, seed)
            for move in moves:
                again.move(move)
            if again.log != first.log or again.path != first.path:
                return False
    return True


def main() -> None:
    """Run every measure and print them; optionally save them as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=10_000, help="games per level")
    parser.add_argument("--other-games", type=int, default=2_000)
    parser.add_argument("--json", type=Path, help="save the results to this file")
    args = parser.parse_args()
    random.seed(0)
    crypt = bundled_map(MAIN_MAP)
    data: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "results": [],
    }
    for player in PLAYERS:
        data["results"] += results(crypt, player, args.games)
    for name in bundled_names():
        if name != MAIN_MAP:
            data["results"] += results(bundled_map(name), "auto", args.other_games)
    data["speed"] = {
        level.label: {
            **turn_times(crypt, level, 50_000),
            "decision_us": decision_time(crypt, level, 300),
        }
        for level in Difficulty
    }
    data["decision_by_size_us"] = {
        name: decision_time(bundled_map(name), Difficulty.MEDIUM, 200)
        for name in bundled_names()
    }
    data["replay_identical"] = replay_check(crypt, 100)
    print(json.dumps({k: data[k] for k in ("speed", "decision_by_size_us")}, indent=2))
    print("replay identical:", data["replay_identical"])
    if args.json:
        args.json.write_text(json.dumps(data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
