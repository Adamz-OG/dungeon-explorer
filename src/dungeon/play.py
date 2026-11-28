"""Interactive game loop, with input and output passed in as functions."""

from __future__ import annotations

from collections.abc import Callable

from dungeon.autoplayer import AutoPlayer
from dungeon.game import Game, Status
from dungeon.geometry import Direction
from dungeon.text import BAD_KEY, MOVE_PROMPT, QUIT, WALL, describe, render, status_line

KEYS = {
    "w": Direction.UP,
    "a": Direction.LEFT,
    "s": Direction.DOWN,
    "d": Direction.RIGHT,
}
HINT_KEY = "?"
QUIT_KEY = "q"

Read = Callable[[str], str]
Write = Callable[[str], None]


def play(game: Game, read: Read, write: Write) -> Status:
    """Run a game until it ends or the player quits; return the final status.

    ``read`` shows a prompt and returns the line typed by the player, ``write``
    prints one block of text. A quit leaves the status at ``PLAYING``.
    """
    helper = AutoPlayer()
    for event in game.log:
        write(describe(event))
    while not game.finished:
        view = game.view()
        helper.observe(view)
        write(render(view))
        write(status_line(view))
        key = read(MOVE_PROMPT).strip().lower()
        if key == QUIT_KEY:
            write(QUIT)
            break
        turn = _answer(game, helper, key)
        for line in turn:
            write(line)
    return game.status


def _answer(game: Game, helper: AutoPlayer, key: str) -> list[str]:
    """Lines to show after a key: a hint, an error or the events of the move."""
    if key == HINT_KEY:
        return [hint(game, helper)]
    direction = KEYS.get(key)
    if direction is None:
        return [BAD_KEY]
    if not game.can_move(direction):
        return [WALL]
    return [describe(event) for event in game.move(direction)]


def hint(game: Game, helper: AutoPlayer) -> str:
    """Describe the move the automatic player would make now."""
    direction = helper.choose(game.view())
    key = next(k for k, d in KEYS.items() if d is direction)
    return f"Hint: {key} ({direction.name.lower()} {direction.arrow})"
