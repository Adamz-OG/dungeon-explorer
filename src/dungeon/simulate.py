"""Whole games played by an automatic player, and statistics over many seeds."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from statistics import mean, median

from dungeon.autoplayer import AutoPlayer, Player
from dungeon.dungeon_map import DungeonMap
from dungeon.events import Fight, KitUsed, TrapSprung
from dungeon.game import Game, Status
from dungeon.rules import Difficulty

TURNS_PER_CELL = 10
"""A game stops unfinished after ``10 x size x size`` turns."""


@dataclass(frozen=True)
class Outcome:
    """How one game ended."""

    seed: int
    won: bool
    finished: bool
    turns: int
    hp: int
    treasures_left: int
    fights: int
    damage_taken: int
    kits_used: int
    killed_by_trap: bool


@dataclass(frozen=True)
class Summary:
    """Statistics over many games on the same map and level."""

    games: int
    wins: int
    win_rate: float
    mean_turns: float
    median_turns: float
    killed_by_monster: int
    killed_by_trap: int
    unfinished: int


def play_out(game: Game, player: Player, max_turns: int | None = None) -> Outcome:
    """Let ``player`` play ``game`` until it ends or reaches ``max_turns``."""
    limit = max_turns if max_turns is not None else TURNS_PER_CELL * game.size**2
    while not game.finished and game.turn < limit:
        game.move(player.choose(game.view()))
    return outcome_of(game)


def outcome_of(game: Game) -> Outcome:
    """Summarise a game from its event log."""
    fights = [event for event in game.log if isinstance(event, Fight)]
    return Outcome(
        seed=game.seed,
        won=game.status is Status.WON,
        finished=game.finished,
        turns=game.turn,
        hp=game.hp,
        treasures_left=len(game.treasures),
        fights=len(fights),
        damage_taken=sum(fight.damage for fight in fights),
        kits_used=sum(isinstance(event, KitUsed) for event in game.log),
        killed_by_trap=any(isinstance(event, TrapSprung) for event in game.log),
    )


def run_games(
    dungeon: DungeonMap,
    difficulty: Difficulty,
    seeds: Iterable[int],
    make_player: Callable[[int], Player] = lambda seed: AutoPlayer(),
) -> list[Outcome]:
    """Play one game per seed, each with a fresh player."""
    return [
        play_out(Game(dungeon, difficulty, seed), make_player(seed)) for seed in seeds
    ]


def summarize(outcomes: list[Outcome]) -> Summary:
    """Win rate, length of the won games and causes of defeat."""
    if not outcomes:
        raise ValueError("no game to summarize")
    won = [outcome.turns for outcome in outcomes if outcome.won]
    lost = [outcome for outcome in outcomes if outcome.finished and not outcome.won]
    traps = sum(outcome.killed_by_trap for outcome in lost)
    return Summary(
        games=len(outcomes),
        wins=len(won),
        win_rate=len(won) / len(outcomes),
        mean_turns=mean(won) if won else 0.0,
        median_turns=median(won) if won else 0.0,
        killed_by_monster=len(lost) - traps,
        killed_by_trap=traps,
        unfinished=sum(not outcome.finished for outcome in outcomes),
    )
