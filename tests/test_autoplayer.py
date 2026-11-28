import random
from collections import deque

import pytest

from dungeon.autoplayer import AutoPlayer, RandomWalker, first_step
from dungeon.dungeon_map import bundled_map
from dungeon.game import Game, Status, View
from dungeon.geometry import ORTHOGONAL, Direction, Position, neighbors, shift
from dungeon.rules import Difficulty
from helpers import make_game

UP, DOWN, LEFT, RIGHT = Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT


# --------------------------------------------------------------- first_step
def test_first_step_goes_straight_to_a_target() -> None:
    assert first_step(5, (0, 0), {(0, 4)}) is RIGHT
    assert first_step(5, (0, 0), {(4, 0)}) is DOWN
    assert first_step(5, (4, 4), {(0, 4)}) is UP
    assert first_step(5, (4, 4), {(4, 0)}) is LEFT


def test_first_step_breaks_ties_up_down_left_right() -> None:
    assert first_step(5, (2, 2), {(1, 1)}) is UP
    assert first_step(5, (2, 2), {(3, 3)}) is DOWN
    assert first_step(5, (2, 2), {(0, 2), (4, 2)}) is UP


def test_first_step_prefers_the_nearest_target() -> None:
    assert first_step(9, (4, 4), {(0, 0), (4, 6)}) is RIGHT


def test_first_step_goes_around_walls() -> None:
    walls = {(0, 1), (1, 1), (2, 1)}
    assert first_step(4, (0, 0), {(0, 2)}, walls) is DOWN


def test_first_step_without_reachable_target() -> None:
    assert first_step(4, (0, 0), set()) is None
    assert first_step(4, (0, 0), {(0, 0)}) is None
    assert first_step(4, (0, 0), {(3, 3)}, {(0, 1), (1, 0)}) is None
    assert first_step(4, (0, 0), {(1, 1)}, {(1, 1)}) is None


def distances(size: int, start: Position, walls: set[Position]) -> dict[Position, int]:
    """Independent flood fill, used as a reference."""
    dist = {start: 0}
    todo = deque([start])
    while todo:
        cell = todo.popleft()
        for nxt in neighbors(cell, size, ORTHOGONAL):
            if nxt not in walls and nxt not in dist:
                dist[nxt] = dist[cell] + 1
                todo.append(nxt)
    return dist


def test_following_first_step_takes_a_shortest_path() -> None:
    rng = random.Random(11)
    for _ in range(400):
        size = rng.randint(4, 9)
        cells = [(r, c) for r in range(size) for c in range(size)]
        start = rng.choice(cells)
        walls = set(rng.sample(cells, rng.randint(0, size * size // 3))) - {start}
        targets = set(rng.sample(cells, rng.randint(1, 4))) - walls - {start}
        dist = distances(size, start, walls)
        reachable = [dist[t] for t in targets if t in dist]
        cell, steps = start, 0
        while (direction := first_step(size, cell, targets, walls)) is not None:
            cell = shift(cell, direction.value)
            assert cell not in walls
            steps += 1
            if cell in targets:
                break
        if reachable:
            assert cell in targets
            assert steps == min(reachable)
        else:
            assert steps == 0


# ------------------------------------------------------------------- memory
def view_of(picture: str, level: Difficulty = Difficulty.HARD) -> View:
    return make_game(picture, level).view()


def test_no_warning_makes_the_cells_around_safe() -> None:
    bot = AutoPlayer()
    bot.observe(view_of("P . . .\n. . . .\n. . X .\n. . . T"))
    assert {(0, 1), (1, 0), (1, 1)} <= bot.safe
    assert bot.traps == set()
    assert bot.open_clues == set()


def test_warnings_locate_a_trap_like_minesweeper() -> None:
    game = make_game("P . . .\n. . . .\n. . . .\nX . . T")
    bot = AutoPlayer()
    bot.observe(game.view())
    for direction in (DOWN, DOWN):
        game.move(direction)
        bot.observe(game.view())
    assert bot.suspects(4) == {(3, 0), (3, 1)}
    assert bot.traps == set()
    for direction in (RIGHT, RIGHT):
        game.move(direction)
        bot.observe(game.view())
    assert bot.traps == {(3, 0)}
    assert bot.suspects(4) == set()
    assert bot.open_clues == set()


def test_cells_with_a_known_count_become_traps() -> None:
    game = make_game("P X . .\nX . . .\n. . . .\n. . . T", Difficulty.HARD)
    bot = AutoPlayer()
    bot.safe.add((1, 1))
    bot.observe(game.view())
    assert bot.traps == {(0, 1), (1, 0)}
    assert bot.suspects(4) == set()


def test_monsters_and_kits_mark_cells_without_trap_or_treasure() -> None:
    view = view_of("P . . .\n. A . .\n. . + .\n. . . T")
    bot = AutoPlayer()
    bot.observe(view)
    assert {(1, 1), (2, 2)} <= bot.safe
    assert {(1, 1), (2, 2), (0, 0)} <= bot.empty


@pytest.mark.parametrize("seed", range(25))
def test_deductions_are_always_right(seed: int) -> None:
    game = Game(bundled_map("crypt"), Difficulty.HARD, seed)
    bot = AutoPlayer()
    while not game.finished and game.turn < 1000:
        direction = bot.choose(game.view())
        assert bot.traps <= game.traps
        assert not bot.safe & game.traps
        assert not bot.empty & game.treasures
        game.move(direction)


# ---------------------------------------------------------------- decisions
def test_targets_are_visible_treasures_when_there_are_some() -> None:
    view = view_of("P . T .\n. . . .\n. . . .\n. . . T", Difficulty.EASY)
    assert AutoPlayer().targets(view) == {(0, 2), (3, 3)}


def test_targets_are_unexplored_cells_when_treasures_are_hidden() -> None:
    view = view_of("P . A .\n. . . .\n. . + .\n. . . T", Difficulty.MEDIUM)
    bot = AutoPlayer()
    bot.observe(view)
    goals = bot.targets(view)
    assert (0, 0) not in goals
    assert (0, 2) not in goals
    assert (2, 2) in goals
    assert len(goals) == 16 - 2


def test_avoids_a_monster_on_the_way() -> None:
    view = view_of("P A T .\n. . . .\n. . . .\n. . . .", Difficulty.EASY)
    assert AutoPlayer().choose(view) is DOWN


def test_walks_through_a_monster_when_there_is_no_other_way() -> None:
    game = make_game("P A T .\nX X X X\n. . . .\n. . . .")
    bot = AutoPlayer()
    bot.traps |= game.traps
    assert bot.choose(game.view()) is RIGHT


def test_keeps_away_from_cells_a_monster_can_reach() -> None:
    game = make_game(". H . .\n. . . .\n. P . .\n. . . T", Difficulty.MEDIUM)
    view = game.view()
    assert view.threats == {(0, 0): 24, (0, 2): 24, (1, 1): 24}
    bot = AutoPlayer()
    bot.empty = {(r, c) for r in range(4) for c in range(4)} - {(1, 0)}
    assert first_step(4, (2, 1), {(1, 0)}, {(0, 1)}) is UP
    assert bot.choose(view) is LEFT


def test_a_blow_it_would_survive_is_not_a_danger() -> None:
    game = make_game(". H . .\n. . . .\n. P . .\n. . . T", Difficulty.MEDIUM)
    game.hp = 30
    bot = AutoPlayer()
    bot.empty = {(r, c) for r in range(4) for c in range(4)} - {(1, 0)}
    assert bot.choose(game.view()) is UP


def test_the_worst_blow_counts_where_monsters_overlap() -> None:
    game = make_game(
        ". . . . .\n. A . E .\n. . . . .\n. . . . .\nP . . . T", Difficulty.HARD
    )
    threats = game.view().threats
    assert threats[(1, 2)] == 15
    assert threats[(0, 0)] == 3
    assert (3, 2) not in threats


def test_falls_back_on_a_legal_move() -> None:
    game = make_game("P X . .\nX . . .\n. . . .\n. . . T", Difficulty.HARD)
    bot = AutoPlayer()
    bot.safe.add((1, 1))
    assert bot.choose(game.view()) is DOWN
    assert bot.traps == {(0, 1), (1, 0)}
    bot.traps.discard((0, 1))
    assert bot._any_move(game.view()) is RIGHT


@pytest.mark.parametrize("name", ["cellar", "crypt", "catacombs"])
@pytest.mark.parametrize("level", [Difficulty.EASY, Difficulty.MEDIUM])
def test_wins_easy_and_medium_games(name: str, level: Difficulty) -> None:
    dungeon = bundled_map(name)
    for seed in range(15):
        game = Game(dungeon, level, seed)
        bot = AutoPlayer()
        while not game.finished and game.turn < 1000:
            game.move(bot.choose(game.view()))
        assert game.status is Status.WON


def test_random_walker_is_reproducible_and_legal() -> None:
    game = Game(bundled_map("crypt"), Difficulty.EASY, 0)
    first, second = RandomWalker(3), RandomWalker(3)
    for _ in range(50):
        view = game.view()
        move = first.choose(view)
        assert second.choose(view) is move
        assert move in view.legal_moves()
        game.move(move)
        if game.finished:
            break
