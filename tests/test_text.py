import pytest

from dungeon.dungeon_map import parse_map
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
from dungeon.geometry import Direction
from dungeon.rules import Difficulty
from dungeon.text import (
    all_symbols,
    announce_monsters,
    describe,
    draw,
    render,
    render_all,
    render_trail,
    status_line,
    visible_cells,
)
from helpers import make_game

PICTURE = "P . T .\n. A . X\n. + . .\n. . . T"


def test_draw_frames_the_grid() -> None:
    assert draw(4, {(0, 0): "P", (3, 3): "T"}) == (
        "+---------+\n| P * * * |\n| * * * * |\n| * * * * |\n| * * * T |\n+---------+"
    )


def test_every_line_has_the_same_width() -> None:
    lines = draw(10, {}).splitlines()
    assert len(lines) == 12
    assert {len(line) for line in lines} == {23}


def test_easy_view_shows_treasures_but_never_traps() -> None:
    game = make_game(PICTURE, Difficulty.EASY)
    assert render(game.view()).splitlines()[1:5] == [
        "| P * T * |",
        "| * A * * |",
        "| * + * * |",
        "| * * * T |",
    ]


def test_hard_view_hides_treasures() -> None:
    game = make_game(PICTURE, Difficulty.HARD)
    cells = visible_cells(game.view())
    assert cells == {(0, 0): "P", (1, 1): "A", (2, 1): "+"}


def test_render_all_reveals_everything() -> None:
    game = make_game(PICTURE, Difficulty.HARD)
    assert render_all(game).splitlines()[2] == "| * A * X |"
    assert all_symbols(game)[(3, 3)] == "T"


def test_trail_marks_visited_cells() -> None:
    game = make_game(PICTURE, Difficulty.EASY)
    game.move(Direction.DOWN)
    game.move(Direction.DOWN)
    lines = render_trail(game).splitlines()
    assert lines[1] == "| . * T * |"
    assert lines[3] == "| P + * * |"


def test_status_line() -> None:
    game = make_game(PICTURE, Difficulty.MEDIUM)
    assert status_line(game.view()) == "HP: 20  |  treasures left: 2  |  turn 0"


@pytest.mark.parametrize(
    ("event", "text"),
    [
        (TreasureFound((1, 2), 2), "You found a treasure! (2 left)"),
        (TreasureFound((1, 2), 0), "You found the last treasure!"),
        (Fight("C", 9, (1, 1), False), "You fight monster C: you lose 9 HP."),
        (Fight("H", 24, (1, 1), True), "Monster H attacks you: you lose 24 HP."),
        (KitUsed((2, 1), 5), "You use a medical kit: +5 HP."),
        (TrapSprung((1, 3)), "You stepped on a trap!"),
        (TrapWarning(1), "Careful: 1 trap in the cells around you."),
        (TrapWarning(3), "Careful: 3 traps in the cells around you."),
        (KitAppeared((4, 7)), "A medical kit appeared at (4, 7)."),
        (MonsterAppeared("E", 15, (3, 9)), "Monster E (15 damage) appeared at (3, 9)."),
        (GameOver(True), "You collected every treasure. Victory!"),
        (GameOver(False), "You died... Game over."),
    ],
)
def test_describe(event: Event, text: str) -> None:
    assert describe(event) == text


def test_announce_monsters_groups_by_type() -> None:
    dungeon = parse_map("Taille : 6\nMonstre D : 2,5\nMonstre B : 1,1 ; 4,4")
    assert announce_monsters(dungeon) == [
        "2 monsters B (6 damage) at (1, 1), (4, 4)",
        "1 monster D (12 damage) at (2, 5)",
    ]
