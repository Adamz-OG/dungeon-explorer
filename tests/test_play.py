from collections.abc import Iterator

from dungeon.autoplayer import AutoPlayer
from dungeon.dungeon_map import bundled_map
from dungeon.events import KitAppeared
from dungeon.game import Game, Status
from dungeon.play import KEYS, hint, play
from dungeon.rules import Difficulty
from dungeon.text import BAD_KEY, MOVE_PROMPT, QUIT, WALL
from helpers import make_game


class Console:
    """Scripted keyboard and captured screen."""

    def __init__(self, keys: list[str]) -> None:
        self.keys: Iterator[str] = iter(keys)
        self.prompts: list[str] = []
        self.lines: list[str] = []

    def read(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return next(self.keys)

    def write(self, text: str) -> None:
        self.lines.append(text)


def test_keys_are_wasd() -> None:
    assert {k: d.name for k, d in KEYS.items()} == {
        "w": "UP",
        "a": "LEFT",
        "s": "DOWN",
        "d": "RIGHT",
    }


def test_play_until_victory() -> None:
    game = make_game("P T . .\n. . . .\n. . . .\n. . . .")
    console = Console(["d"])
    assert play(game, console.read, console.write) is Status.WON
    assert console.prompts == [MOVE_PROMPT]
    assert console.lines[-2:] == [
        "You found the last treasure!",
        "You collected every treasure. Victory!",
    ]


def test_bad_keys_and_walls_do_not_use_a_turn() -> None:
    game = make_game("P . T .\n. . . .\n. . . .\n. . . .")
    console = Console(["x", "", "w", "D", "d"])
    assert play(game, console.read, console.write) is Status.WON
    assert BAD_KEY in console.lines
    assert WALL in console.lines
    assert game.turn == 2


def test_quit_leaves_the_game_unfinished() -> None:
    game = make_game("P . T .\n. . . .\n. . . .\n. . . .")
    console = Console([" Q "])
    assert play(game, console.read, console.write) is Status.PLAYING
    assert console.lines[-1] == QUIT


def test_losing() -> None:
    game = make_game("P J . .\n. . . .\n. . . .\n. . . T", Difficulty.MEDIUM)
    console = Console(["d"])
    assert play(game, console.read, console.write) is Status.LOST
    assert console.lines[-1] == "You died... Game over."


def test_hint_suggests_the_automatic_move() -> None:
    game = make_game("P A T .\n. . . .\n. . . .\n. . . .")
    assert hint(game, AutoPlayer()) == "Hint: s (down ↓)"
    console = Console(["?", "q"])
    play(game, console.read, console.write)
    assert "Hint: s (down ↓)" in console.lines
    assert game.turn == 0


def test_following_every_hint_wins_an_easy_game() -> None:
    game = Game(bundled_map("crypt"), Difficulty.EASY, 6)
    console = Console([])

    def read(prompt: str) -> str:
        console.write(prompt)
        return hint(game, AutoPlayer())[6]

    assert play(game, read, console.write) is Status.WON


def test_events_logged_before_the_first_turn_are_shown() -> None:
    game = make_game("P T . .\n. . . .\n. . . .\n. . . .")
    game.log.append(KitAppeared((2, 2)))
    console = Console(["q"])
    play(game, console.read, console.write)
    assert console.lines[0] == "A medical kit appeared at (2, 2)."
