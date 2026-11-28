import pytest

from dungeon.autoplayer import AutoPlayer, RandomWalker
from dungeon.dungeon_map import bundled_map
from dungeon.events import Fight
from dungeon.game import Game, Status, View
from dungeon.geometry import Direction
from dungeon.rules import Difficulty
from dungeon.simulate import (
    TURNS_PER_CELL,
    Outcome,
    outcome_of,
    play_out,
    run_games,
    summarize,
)
from helpers import make_game

CRYPT = bundled_map("crypt")


def test_play_out_finishes_an_easy_game() -> None:
    game = Game(CRYPT, Difficulty.EASY, 0)
    outcome = play_out(game, AutoPlayer())
    assert outcome.won and outcome.finished
    assert outcome.seed == 0
    assert outcome.turns == game.turn == len(game.path) - 1
    assert outcome.treasures_left == 0
    assert outcome.hp == game.hp


def test_play_out_stops_at_the_turn_limit() -> None:
    game = Game(CRYPT, Difficulty.EASY, 0)
    outcome = play_out(game, AutoPlayer(), max_turns=3)
    assert outcome.turns == 3
    assert not outcome.finished and not outcome.won
    assert game.status is Status.PLAYING


def test_default_turn_limit_depends_on_the_size() -> None:
    class Bouncer:
        def choose(self, view: View) -> Direction:
            return Direction.RIGHT if view.player == (0, 0) else Direction.LEFT

    game = make_game("P . . .\n. . . .\n. . . .\n. . . T")
    outcome = play_out(game, Bouncer())
    assert outcome.turns == TURNS_PER_CELL * 16
    assert not outcome.finished


def test_outcome_counts_fights_damage_and_kits() -> None:
    game = make_game("P C + .\n. . . .\n. . . .\n. . . T")
    game.move(game.legal_moves()[1])
    game.move(game.legal_moves()[-1])
    outcome = outcome_of(game)
    assert outcome.fights == 1
    assert outcome.damage_taken == 9
    assert outcome.kits_used == 1
    assert not outcome.killed_by_trap
    assert isinstance(game.log[0], Fight)


def test_trap_deaths_are_recorded() -> None:
    game = make_game("P X . .\n. . . .\n. . . .\n. . . T")
    game.move(game.legal_moves()[1])
    outcome = outcome_of(game)
    assert outcome.killed_by_trap and outcome.finished and not outcome.won


def test_run_games_is_reproducible() -> None:
    first = run_games(CRYPT, Difficulty.HARD, range(20))
    again = run_games(CRYPT, Difficulty.HARD, range(20))
    assert first == again
    assert [o.seed for o in first] == list(range(20))


def test_summary_of_easy_games() -> None:
    summary = summarize(run_games(CRYPT, Difficulty.EASY, range(30)))
    assert summary.games == summary.wins == 30
    assert summary.win_rate == 1.0
    assert summary.mean_turns > 0
    assert summary.killed_by_monster == summary.killed_by_trap == 0
    assert summary.unfinished == 0


def test_summary_splits_the_causes_of_defeat() -> None:
    outcomes = run_games(CRYPT, Difficulty.HARD, range(60), lambda s: RandomWalker(s))
    summary = summarize(outcomes)
    lost = [o for o in outcomes if o.finished and not o.won]
    assert summary.killed_by_monster + summary.killed_by_trap == len(lost)
    assert summary.killed_by_trap == sum(o.killed_by_trap for o in lost)
    assert summary.wins + len(lost) + summary.unfinished == 60


def test_summary_without_wins() -> None:
    outcome = Outcome(1, False, True, 5, 0, 3, 1, 30, 0, False)
    summary = summarize([outcome])
    assert (summary.wins, summary.mean_turns, summary.median_turns) == (0, 0.0, 0.0)
    assert summary.killed_by_monster == 1


def test_summary_needs_games() -> None:
    with pytest.raises(ValueError, match="no game"):
        summarize([])
