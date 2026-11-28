import random
import re
from pathlib import Path

import pytest

from dungeon.dungeon_map import (
    DungeonMap,
    MapError,
    bundled_map,
    bundled_names,
    format_map,
    load_map,
    parse_map,
    read_map,
    strongest,
)
from dungeon.game import Game
from dungeon.rules import MONSTER_SYMBOLS, Difficulty

SAMPLE = """Taille : 7
Monstre D : 2,5
Monstre B : 1,1 ; 4,4 ; 6,0
"""


def test_parse_sample() -> None:
    dungeon = parse_map(SAMPLE, "sample")
    assert dungeon.size == 7
    assert dungeon.name == "sample"
    assert dungeon.monsters == (
        ((1, 1), "B"),
        ((2, 5), "D"),
        ((4, 4), "B"),
        ((6, 0), "B"),
    )


def test_by_symbol_groups_in_alphabetical_order() -> None:
    groups = parse_map(SAMPLE).by_symbol()
    assert list(groups) == ["B", "D"]
    assert groups["B"] == [(1, 1), (4, 4), (6, 0)]


def test_spaces_case_blank_lines_and_crlf_are_accepted() -> None:
    text = (
        "\r\n\r\n  taille:7 \r\nMONSTRE D:2 , 5\r\n\r\n"
        "monstre B :1,1;4,4 ;  6,0\r\n\r\n"
    )
    assert parse_map(text).monsters == parse_map(SAMPLE).monsters


def test_map_without_monsters() -> None:
    dungeon = parse_map("Taille : 4")
    assert dungeon.monsters == ()
    assert strongest(dungeon) is None


def test_strongest_monster() -> None:
    assert strongest(parse_map(SAMPLE)) == "D"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "empty"),
        ("   \n\n", "empty"),
        ("Monstre A : 1,1", "line 1: expected 'Taille"),
        ("Taille : dix", "line 1"),
        ("Taille : 3", "at least 4x4"),
        ("Taille : 5\nMonster A : 1,1", "line 2: expected 'Monstre"),
        ("Taille : 5\nMonstre K : 1,1", "unknown monster 'K'"),
        ("Taille : 5\nMonstre a : 1,1", "unknown monster 'a'"),
        ("Taille : 5\nMonstre AB : 1,1", "unknown monster 'AB'"),
        ("Taille : 5\nMonstre A : 1;1", "position 'row,col'"),
        ("Taille : 5\nMonstre A : 1,1 ;", "position 'row,col'"),
        ("Taille : 5\nMonstre A : -1,2", "position 'row,col'"),
        ("Taille : 5\nMonstre A : 5,0", "outside a 5x5 map"),
        ("Taille : 5\nMonstre A : 0,0", "entrance"),
        ("Taille : 5\nMonstre A : 1,1 ; 1,1", "two monsters at (1, 1)"),
        ("Taille : 5\nMonstre A : 1,1\nMonstre B : 1,1", "line 3: two monsters"),
        ("Taille : 5\nMonstre A : 1,1\nMonstre A : 2,2", "listed twice"),
    ],
)
def test_errors_name_the_line(text: str, message: str) -> None:
    with pytest.raises(MapError, match=re.escape(message)):
        parse_map(text)


def random_map(rng: random.Random) -> DungeonMap:
    size = rng.randint(4, 12)
    cells = [(r, c) for r in range(size) for c in range(size) if (r, c) != (0, 0)]
    chosen = rng.sample(cells, rng.randint(0, min(15, len(cells))))
    monsters = tuple(sorted((cell, rng.choice(MONSTER_SYMBOLS)) for cell in chosen))
    return DungeonMap(size, monsters, "random")


def test_format_then_parse_gives_the_same_map() -> None:
    rng = random.Random(4)
    for _ in range(300):
        dungeon = random_map(rng)
        assert parse_map(format_map(dungeon), "random") == dungeon


def test_format_writes_one_line_per_type() -> None:
    assert format_map(parse_map(SAMPLE)) == (
        "Taille : 7\nMonstre B : 1,1 ; 4,4 ; 6,0\nMonstre D : 2,5\n"
    )


def test_read_map_uses_the_file_name(tmp_path: Path) -> None:
    path = tmp_path / "salle.txt"
    path.write_text(SAMPLE, encoding="utf-8")
    dungeon = read_map(path)
    assert dungeon.name == "salle"
    assert dungeon.size == 7
    assert load_map(str(path)) == dungeon


def test_bundled_maps_sorted_by_size() -> None:
    assert bundled_names() == ["cellar", "crypt", "catacombs"]
    sizes = [bundled_map(name).size for name in bundled_names()]
    assert sizes == [6, 10, 15]


@pytest.mark.parametrize("name", ["cellar", "crypt", "catacombs"])
def test_bundled_maps_are_playable_at_every_level(name: str) -> None:
    dungeon = load_map(name)
    assert dungeon.name == name
    assert parse_map(format_map(dungeon), name) == dungeon
    for level in Difficulty:
        assert not Game(dungeon, level, 0).finished


def test_unknown_bundled_map() -> None:
    with pytest.raises(MapError, match="no bundled map named 'nowhere'"):
        load_map("nowhere")
