from pathlib import Path

import pytest

from dungeon.compat import (
    afficher_grille,
    deplacer_personnage,
    grille_string,
    lire_carte,
    nouvelle_partie,
)
from dungeon.game import Game
from dungeon.text import render

MAP = "Taille : 6\nMonstre C : 4,4\nMonstre A : 1,2 ; 3,1\n"


@pytest.fixture
def map_file(tmp_path: Path) -> str:
    path = tmp_path / "carte.txt"
    path.write_text(MAP, encoding="utf-8")
    return str(path)


def test_lire_carte_returns_a_flat_dictionary(map_file: str) -> None:
    assert lire_carte(map_file) == {"Taille": 6, "A": [(1, 2), (3, 1)], "C": [(4, 4)]}


def test_nouvelle_partie_uses_seed_ten(map_file: str) -> None:
    game = nouvelle_partie(map_file, 2)
    again = nouvelle_partie(map_file, 2, 10)
    assert isinstance(game, Game)
    assert game.seed == 10
    assert (game.treasures, game.traps) == (again.treasures, again.traps)


def test_grille_string_is_the_player_view(map_file: str) -> None:
    game = nouvelle_partie(map_file, 1)
    assert grille_string(game) == render(game.view())


def test_afficher_grille_prints_grid_and_status(
    map_file: str, capsys: pytest.CaptureFixture[str]
) -> None:
    game = nouvelle_partie(map_file, 0)
    afficher_grille(game, game.hp, len(game.treasures))
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("+---")
    assert out[-1] == "HP: 100  |  treasures left: 3"


def test_deplacer_personnage_plays_a_move(
    map_file: str, capsys: pytest.CaptureFixture[str]
) -> None:
    game = nouvelle_partie(map_file, 0)
    position, grille, vie = deplacer_personnage("b", (0, 0), game, 100)
    assert (position, grille, vie) == ((1, 0), game, game.hp)
    position, _, vie = deplacer_personnage("d", position, game, vie)
    assert position == (1, 1)
    _, _, vie = deplacer_personnage(" D ", position, game, vie)
    assert vie == 97
    assert "You fight monster A: you lose 3 HP." in capsys.readouterr().out


@pytest.mark.parametrize("letter", ["h", "g", "x", "", "haut"])
def test_refused_moves_change_nothing(map_file: str, letter: str) -> None:
    game = nouvelle_partie(map_file, 0)
    assert deplacer_personnage(letter, (0, 0), game, 100) == ((0, 0), game, 100)
    assert game.turn == 0


def test_state_must_match_the_game(map_file: str) -> None:
    game = nouvelle_partie(map_file, 0)
    with pytest.raises(ValueError, match="does not match"):
        deplacer_personnage("b", (1, 1), game, 100)
    with pytest.raises(ValueError, match="does not match"):
        deplacer_personnage("b", (0, 0), game, 50)
