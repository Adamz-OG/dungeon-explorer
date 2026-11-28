"""The functions required by the assignment, on top of the new engine.

``grille`` is a :class:`~dungeon.game.Game`; the assignment leaves the grid
structure free. Directions use the assignment letters: ``h`` (up), ``b``
(down), ``g`` (left) and ``d`` (right).
"""

from __future__ import annotations

from dungeon.dungeon_map import read_map
from dungeon.game import Game
from dungeon.geometry import Direction, Position
from dungeon.rules import Difficulty
from dungeon.text import describe, render

ASSIGNMENT_SEED = 10
"""Seed required by the assignment."""

LETTERS = {
    "h": Direction.UP,
    "b": Direction.DOWN,
    "g": Direction.LEFT,
    "d": Direction.RIGHT,
}


def lire_carte(fichier: str) -> dict[str, int | list[Position]]:
    """Read a map file: ``{"Taille": n, "A": [(row, col), ...], ...}``."""
    dungeon = read_map(fichier)
    result: dict[str, int | list[Position]] = {"Taille": dungeon.size}
    result.update(dungeon.by_symbol())
    return result


def nouvelle_partie(
    fichier: str, difficulte: int, graine: int = ASSIGNMENT_SEED
) -> Game:
    """Start a game on a map file, seeded with 10 as the assignment requires."""
    return Game(read_map(fichier), Difficulty(difficulte), graine)


def grille_string(grille: Game) -> str:
    """Return the framed grid, as the player sees it."""
    return render(grille.view())


def afficher_grille(grille: Game, vie: int, tresors_restants: int) -> None:
    """Print the grid, then health and treasures left."""
    print(grille_string(grille))
    print(f"HP: {vie}  |  treasures left: {tresors_restants}")


def deplacer_personnage(
    direction: str, position_personnage: Position, grille: Game, vie: int
) -> tuple[Position, Game, int]:
    """Play one move and return ``(position, grille, vie)``.

    An unknown letter or a move out of the dungeon changes nothing: the
    caller asks again, and no turn is played.
    """
    if position_personnage != grille.player or vie != grille.hp:
        raise ValueError("the position or health does not match the game")
    move = LETTERS.get(direction.strip().lower())
    if move is not None and grille.can_move(move):
        for event in grille.move(move):
            print(describe(event))
    return grille.player, grille, grille.hp
