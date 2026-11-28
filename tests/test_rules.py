import pytest

from dungeon.geometry import ALL_AROUND, ORTHOGONAL
from dungeon.rules import (
    KIT_HEAL,
    MONSTER_SYMBOLS,
    RULES,
    START,
    Difficulty,
    MonsterMoves,
    damage,
)


def test_damage_is_three_times_the_rank() -> None:
    assert damage("A") == 3
    assert damage("J") == 30
    assert [damage(s) for s in MONSTER_SYMBOLS] == list(range(3, 31, 3))


@pytest.mark.parametrize("symbol", ["a", "K", "", "AB", "*", "1"])
def test_damage_rejects_unknown_monsters(symbol: str) -> None:
    with pytest.raises(ValueError, match="A to J"):
        damage(symbol)


def test_difficulty_numbers_and_labels() -> None:
    assert [int(d) for d in Difficulty] == [0, 1, 2]
    assert [d.label for d in Difficulty] == ["easy", "medium", "hard"]


def test_levels_follow_the_assignment() -> None:
    easy, medium, hard = (RULES[d] for d in Difficulty)
    assert (easy.hp, medium.hp, hard.hp) == (100, 20, 10)
    assert (easy.treasures, medium.treasures, hard.treasures) == (3, 6, 10)
    assert (easy.treasures_visible, medium.treasures_visible) == (True, False)
    assert not hard.treasures_visible
    assert (easy.traps, medium.traps, hard.traps) == (0, 0, 3)
    assert (hard.kit_every, hard.monster_every) == (3, 5)
    assert easy.kit_every == medium.kit_every == 0
    assert easy.monster_every == medium.monster_every == 0


def test_monster_moves_per_level() -> None:
    assert RULES[Difficulty.EASY].monster_moves is MonsterMoves.NONE
    assert RULES[Difficulty.MEDIUM].monster_moves.offsets == ORTHOGONAL
    assert RULES[Difficulty.HARD].monster_moves.offsets == ALL_AROUND
    assert MonsterMoves.NONE.offsets == ()


def test_constants() -> None:
    assert START == (0, 0)
    assert KIT_HEAL == 5
    assert MONSTER_SYMBOLS == "ABCDEFGHIJ"
