import pytest

from dungeon.geometry import (
    ALL_AROUND,
    ORTHOGONAL,
    Direction,
    Position,
    all_cells,
    inside,
    neighbors,
    shift,
)


def test_directions_are_the_four_unit_moves() -> None:
    assert [d.value for d in Direction] == [(-1, 0), (1, 0), (0, -1), (0, 1)]
    assert [d.value for d in Direction] == list(ORTHOGONAL)


def test_arrows_are_distinct() -> None:
    assert [d.arrow for d in Direction] == ["↑", "↓", "←", "→"]


def test_shift_adds_offsets() -> None:
    assert shift((2, 3), (-1, 0)) == (1, 3)
    assert shift((0, 0), (1, 1)) == (1, 1)


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ((0, 0), True),
        ((3, 3), True),
        ((-1, 0), False),
        ((0, 4), False),
        ((4, 2), False),
    ],
)
def test_inside(cell: Position, expected: bool) -> None:
    assert inside(cell, 4) is expected


def test_all_around_has_eight_distinct_offsets_without_zero() -> None:
    assert len(set(ALL_AROUND)) == 8
    assert (0, 0) not in ALL_AROUND
    assert ALL_AROUND[:4] == ORTHOGONAL


@pytest.mark.parametrize(
    ("cell", "four", "eight"),
    [((0, 0), 2, 3), ((0, 2), 3, 5), ((2, 2), 4, 8), ((4, 4), 2, 3)],
)
def test_neighbors_stay_on_the_grid(cell: Position, four: int, eight: int) -> None:
    assert len(neighbors(cell, 5, ORTHOGONAL)) == four
    assert len(neighbors(cell, 5, ALL_AROUND)) == eight
    assert all(inside(c, 5) for c in neighbors(cell, 5, ALL_AROUND))


def test_neighbors_keep_offset_order() -> None:
    assert neighbors((1, 1), 3, ORTHOGONAL) == ((0, 1), (2, 1), (1, 0), (1, 2))


def test_all_cells_row_by_row() -> None:
    cells = all_cells(4)
    assert len(cells) == 16
    assert cells[:5] == [(0, 0), (0, 1), (0, 2), (0, 3), (1, 0)]
    assert cells == sorted(cells)
