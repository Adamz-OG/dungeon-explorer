import random
from collections import Counter
from collections.abc import Iterator

import pytest

from dungeon.dungeon_map import DungeonMap, bundled_map, parse_map
from dungeon.events import (
    Fight,
    GameOver,
    KitAppeared,
    KitUsed,
    MonsterAppeared,
    TrapSprung,
    TrapWarning,
    TreasureFound,
)
from dungeon.game import Game, GameError, Status
from dungeon.geometry import ALL_AROUND, ORTHOGONAL, Direction, all_cells, neighbors
from dungeon.rules import RULES, START, Difficulty, damage
from helpers import make_game, occupied

UP, DOWN, LEFT, RIGHT = Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT
CRYPT = bundled_map("crypt")


# ------------------------------------------------------------------ setup
@pytest.mark.parametrize("level", list(Difficulty))
def test_new_game_follows_the_level(level: Difficulty) -> None:
    game = Game(CRYPT, level, 3)
    rules = RULES[level]
    assert game.player == START
    assert game.hp == rules.hp
    assert game.turn == 0
    assert game.status is Status.PLAYING
    assert len(game.treasures) == rules.treasures
    assert len(game.traps) == rules.traps
    assert game.kits == set()
    assert game.monsters == dict(CRYPT.monsters)
    assert game.log == []
    assert game.path == [START]


@pytest.mark.parametrize("seed", range(50))
def test_items_go_on_distinct_free_cells(seed: int) -> None:
    game = Game(CRYPT, Difficulty.HARD, seed)
    cells = occupied(game)
    assert len(cells) == len(set(cells))
    assert START not in cells


def test_same_seed_same_placement_and_other_seeds_differ() -> None:
    first = Game(CRYPT, Difficulty.HARD, 7)
    again = Game(CRYPT, Difficulty.HARD, 7)
    assert (first.treasures, first.traps) == (again.treasures, again.traps)
    others = {frozenset(Game(CRYPT, Difficulty.HARD, s).treasures) for s in range(20)}
    assert len(others) == 20


def test_map_too_small_for_the_level() -> None:
    crowded = parse_map("Taille : 4\nMonstre A : 1,1 ; 2,2 ; 3,3")
    with pytest.raises(GameError, match="12 free cells, the hard level needs 13"):
        Game(crowded, Difficulty.HARD, 0)
    assert not Game(crowded, Difficulty.MEDIUM, 0).finished


def test_smallest_map_still_works_in_hard_mode() -> None:
    tiny = parse_map("Taille : 4\nMonstre B : 2,2")
    game = Game(tiny, Difficulty.HARD, 0)
    assert len(game.free_cells()) == 1
    assert game.view().legal_moves() == [DOWN, RIGHT]


# ------------------------------------------------------------------- moves
def test_moves_inside_the_dungeon_only() -> None:
    game = make_game("P . . .\n. . . .\n. . . .\n. . . T")
    assert game.legal_moves() == [DOWN, RIGHT]
    assert not game.can_move(UP)
    with pytest.raises(GameError, match="would leave the dungeon"):
        game.move(LEFT)
    assert (game.player, game.turn, game.path) == (START, 0, [START])


def test_a_move_changes_position_turn_and_path() -> None:
    game = make_game("P . . .\n. . . .\n. . . .\n. . . T")
    assert game.move(RIGHT) == []
    assert game.move(DOWN) == []
    assert game.player == (1, 1)
    assert game.turn == 2
    assert game.path == [(0, 0), (0, 1), (1, 1)]


def test_treasures_then_victory() -> None:
    game = make_game("P T T .\n. . . .\n. . . .\n. . . .")
    assert game.move(RIGHT) == [TreasureFound((0, 1), 1)]
    assert game.move(RIGHT) == [TreasureFound((0, 2), 0), GameOver(won=True)]
    assert game.status is Status.WON
    assert game.finished
    assert game.legal_moves() == []
    with pytest.raises(GameError, match="game is over"):
        game.move(RIGHT)


def test_fighting_a_monster_removes_it() -> None:
    game = make_game("P C . .\n. . . .\n. . . T\n. . . .")
    assert game.move(RIGHT) == [Fight("C", 9, (0, 1), monster_moved=False)]
    assert game.hp == 100 - 9
    assert (0, 1) not in game.monsters


def test_health_stops_at_zero_and_the_game_is_lost() -> None:
    game = make_game("P J . .\n. . . .\n. . . T\n. . . .", Difficulty.MEDIUM)
    events = game.move(RIGHT)
    assert events == [Fight("J", 30, (0, 1), monster_moved=False), GameOver(won=False)]
    assert game.hp == 0
    assert game.status is Status.LOST


def test_medical_kit_heals_five() -> None:
    game = make_game("P + . .\n. . . .\n. . . T\n. . . .")
    game.hp = 7
    assert game.move(RIGHT) == [KitUsed((0, 1), 5)]
    assert game.hp == 12
    assert game.kits == set()


def test_trap_kills_at_once() -> None:
    game = make_game("P X . .\n. . . .\n. . . T\n. . . .")
    assert game.move(RIGHT) == [TrapSprung((0, 1)), GameOver(won=False)]
    assert (game.hp, game.status) == (0, Status.LOST)


def test_trap_warning_counts_the_eight_cells_around() -> None:
    game = make_game("P . X .\n. . . .\n. X . X\n. . . T")
    assert game.move(DOWN) == [TrapWarning(1)]
    assert game.move(RIGHT) == [TrapWarning(2)]
    assert game.view().nearby_traps == 2


# ---------------------------------------------------------------- monsters
def test_easy_monsters_never_move() -> None:
    game = Game(CRYPT, Difficulty.EASY, 1)
    rng = random.Random(1)
    while not game.finished and game.turn < 200:
        game.move(rng.choice(game.legal_moves()))
        assert set(game.monsters.items()) <= set(CRYPT.monsters)


def test_medium_only_the_strongest_type_moves_orthogonally() -> None:
    game = Game(CRYPT, Difficulty.MEDIUM, 2)
    assert game.mobile == frozenset({"H"})
    rng = random.Random(2)
    for _ in range(60):
        before = dict(game.monsters)
        game.move(rng.choice(game.legal_moves()))
        if game.finished:
            break
        others_before = {c for c, s in before.items() if s != "H"}
        assert {c for c, s in game.monsters.items() if s != "H"} <= others_before
        starts = [c for c, s in before.items() if s == "H"]
        for cell in (c for c, s in game.monsters.items() if s == "H"):
            assert any(
                cell == b or cell in neighbors(b, 10, ORTHOGONAL) for b in starts
            )


def test_medium_without_the_strongest_nobody_moves() -> None:
    game = make_game("P H . .\n. . . .\n. A . T\n. . . .", Difficulty.MEDIUM)
    game.hp = 100
    game.move(RIGHT)
    assert game.monsters == {(2, 1): "A"}
    game.move(DOWN)
    assert game.monsters == {(2, 1): "A"}
    assert game.view().threats == {}


def test_medium_monster_with_only_the_player_next_to_it_attacks() -> None:
    game = make_game(". T . .\nT H T .\nP . . .\n. . . T", Difficulty.MEDIUM)
    events = game.move(RIGHT)
    assert events == [Fight("H", 24, (2, 1), monster_moved=True), GameOver(won=False)]
    assert game.status is Status.LOST
    assert game.monsters == {}


def test_hard_monster_with_only_the_player_around_attacks() -> None:
    game = make_game("T T T .\nT C T .\n. T T .\nP . . .", Difficulty.HARD)
    assert game.move(UP) == [Fight("C", 9, (2, 0), monster_moved=True)]
    assert game.hp == 1
    assert game.monsters == {}


def test_hard_monsters_move_to_one_of_the_eight_cells_around() -> None:
    game = Game(CRYPT, Difficulty.HARD, 4)
    rng = random.Random(4)
    for _ in range(30):
        before = dict(game.monsters)
        game.move(rng.choice(game.legal_moves()))
        if game.finished:
            break
        for cell in game.monsters:
            if cell in before:
                continue
            spawned = any(
                isinstance(e, MonsterAppeared) and e.position == cell for e in game.log
            )
            assert spawned or any(c in before for c in neighbors(cell, 10, ALL_AROUND))


def test_threats_follow_the_monster_moves() -> None:
    easy = Game(CRYPT, Difficulty.EASY, 0)
    assert easy.view().threats == {}
    medium = Game(CRYPT, Difficulty.MEDIUM, 0)
    expected = {(1, 7), (3, 7), (2, 6), (2, 8), (6, 2), (8, 2), (7, 1), (7, 3)}
    assert medium.view().threats == dict.fromkeys(expected, 24)
    hard = Game(CRYPT, Difficulty.HARD, 0)
    assert len(hard.view().threats) > len(expected)


# ------------------------------------------------------------------ spawns
def blank(size: int) -> str:
    rows = [["."] * size for _ in range(size)]
    rows[0][0], rows[-1][-1] = "P", "T"
    return "\n".join(" ".join(row) for row in rows)


def test_kits_every_three_turns_and_monsters_every_five() -> None:
    game = make_game(blank(10), Difficulty.HARD, seed=8)
    game.hp = 1000
    spawns: dict[int, list[type]] = {}
    for direction in [RIGHT, LEFT] * 8:
        events = game.move(direction)
        kinds = [
            type(e) for e in events if isinstance(e, KitAppeared | MonsterAppeared)
        ]
        if kinds:
            spawns[game.turn + 1] = kinds
    assert spawns == {
        3: [KitAppeared],
        5: [MonsterAppeared],
        6: [KitAppeared],
        9: [KitAppeared],
        10: [MonsterAppeared],
        12: [KitAppeared],
        15: [KitAppeared, MonsterAppeared],
    }


def test_spawned_monster_damage_matches_its_type() -> None:
    game = Game(parse_map("Taille : 10"), Difficulty.HARD, 3)
    rng = random.Random(3)
    while not game.finished and game.turn < 60:
        for event in game.move(rng.choice(game.legal_moves())):
            if isinstance(event, MonsterAppeared):
                assert event.damage == damage(event.symbol)
                assert game.monsters[event.position] == event.symbol


def test_no_spawn_when_the_dungeon_is_full() -> None:
    game = make_game("P T T T\nT T T T\nT T T T\nT T T X", Difficulty.HARD)
    assert game.free_cells() == []
    assert game._spawn_kit() == []
    assert game._spawn_monster() == []
    assert game.kits == set()
    assert game.monsters == {}


# -------------------------------------------------------------- invariants
def random_games(level: Difficulty, count: int) -> Iterator[tuple[Game, random.Random]]:
    for seed in range(count):
        game = Game(CRYPT, level, seed)
        rng = random.Random(seed)
        yield game, rng


@pytest.mark.parametrize("level", list(Difficulty))
def test_invariants_hold_during_random_games(level: Difficulty) -> None:
    for game, rng in random_games(level, 40):
        traps = set(game.traps)
        treasures = len(game.treasures)
        while not game.finished and game.turn < 300:
            game.move(rng.choice(game.legal_moves()))
            cells = occupied(game)
            assert len(cells) == len(set(cells))
            assert game.player not in game.monsters
            assert game.player not in game.kits
            assert game.hp >= 0
            assert game.traps <= traps
            assert len(game.treasures) <= treasures
            treasures = len(game.treasures)
        if game.finished:
            assert isinstance(game.log[-1], GameOver)
            assert (game.status is Status.WON) == (not game.treasures)


@pytest.mark.parametrize("level", list(Difficulty))
def test_a_seed_and_the_moves_replay_the_same_game(level: Difficulty) -> None:
    for seed in range(15):
        moves_rng = random.Random(seed)
        first = Game(CRYPT, level, seed)
        moves = []
        while not first.finished and first.turn < 150:
            moves.append(moves_rng.choice(first.legal_moves()))
            first.move(moves[-1])
        again = Game(CRYPT, level, seed)
        for move in moves:
            again.move(move)
        assert again.log == first.log
        assert again.path == first.path
        assert again.monsters == first.monsters


def test_view_hides_what_the_player_cannot_see() -> None:
    easy, hard = Game(CRYPT, Difficulty.EASY, 0), Game(CRYPT, Difficulty.HARD, 0)
    assert easy.view().treasures == frozenset(easy.treasures)
    view = hard.view()
    assert view.treasures == frozenset()
    assert view.treasures_left == 10
    assert not hasattr(view, "traps")
    assert view.monsters == hard.monsters
    assert view.monsters is not hard.monsters


def test_free_cells_exclude_everything() -> None:
    game = make_game("P T . .\n. A + .\n. X . .\n. . . .")
    free = game.free_cells()
    assert len(free) == 16 - 5
    assert set(free) == set(all_cells(4)) - {(0, 0), (0, 1), (1, 1), (1, 2), (2, 1)}


def test_random_walks_end_in_every_way_at_hard_level() -> None:
    endings: Counter[str] = Counter()
    for game, rng in random_games(Difficulty.HARD, 60):
        while not game.finished and game.turn < 1000:
            game.move(rng.choice(game.legal_moves()))
        endings[type(game.log[-2]).__name__] += 1
    assert endings["Fight"] > 0
    assert endings["TrapSprung"] > 0


def test_dungeon_map_is_not_modified_by_a_game() -> None:
    dungeon = DungeonMap(5, (((1, 1), "J"),), "x")
    game = Game(dungeon, Difficulty.HARD, 0)
    rng = random.Random(0)
    while not game.finished and game.turn < 1000:
        game.move(rng.choice(game.legal_moves()))
    assert dungeon.monsters == (((1, 1), "J"),)
