import runpy
import sys
from pathlib import Path

import pytest

from dungeon import cli


def run(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli.main(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def scripted_input(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> None:
    keys = iter(answers)

    def fake_input(prompt: str = "") -> str:
        try:
            return next(keys)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", fake_input)


def test_maps(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "maps")
    assert code == 0
    assert out.splitlines() == [
        "cellar       6x6  3 monsters",
        "crypt      10x10  7 monsters",
        "catacombs  15x15  10 monsters",
    ]


def test_auto_quiet_wins_an_easy_game(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "auto", "--seed", "3", "--quiet")
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == "map crypt, easy, seed 3"
    assert lines[-1].endswith("100 HP left, won")
    assert "turn" not in out


def test_auto_shows_every_turn(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(
        capsys, "auto", "--map", "cellar", "--difficulty", "1", "--seed", "1"
    )
    assert code == 0
    assert "turn   1" in out
    assert "You found the last treasure!" in out


def test_auto_can_lose(capsys: pytest.CaptureFixture[str]) -> None:
    codes = {
        cli.main(["auto", "--difficulty", "2", "--seed", str(s), "--quiet"])
        for s in range(6)
    }
    capsys.readouterr()
    assert 1 in codes
    assert codes <= {0, 1}


def test_stats_for_one_level(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "stats", "--difficulty", "0", "--games", "5")
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == "map crypt (10x10), auto player"
    assert lines[2].startswith("easy         5     5     100.0 %")


def test_stats_for_every_level_with_the_random_player(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out, _ = run(
        capsys, "stats", "--map", "cellar", "--games", "3", "--player", "random"
    )
    assert code == 0
    assert [line.split()[0] for line in out.splitlines()[2:]] == [
        "easy",
        "medium",
        "hard",
    ]


def test_play_asks_the_difficulty_again_until_it_is_valid(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    scripted_input(monkeypatch, ["x", "7", "1", "q"])
    code, out, _ = run(capsys, "play", "--seed", "4")
    assert code == 2
    assert out.startswith("=== Dungeon explorer ===")
    assert "map crypt, medium, seed 4" in out
    assert "You leave the dungeon." in out


def test_play_quit_at_the_difficulty_prompt(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    scripted_input(monkeypatch, [])
    code, out, _ = run(capsys, "play")
    assert code == 2
    assert "seed" not in out


def test_play_until_the_end(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    scripted_input(monkeypatch, ["d"] * 5)
    code, out, _ = run(
        capsys, "play", "--map", "cellar", "--difficulty", "2", "--seed", "0"
    )
    assert code in (1, 2)
    assert "map cellar, hard, seed 0" in out


def test_play_a_won_game(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "corridor.txt"
    path.write_text("Taille : 4\n", encoding="utf-8")
    keys = ["d", "d", "d", "s", "a", "a", "a", "s", "d", "d", "d", "s", "a", "a", "a"]
    scripted_input(monkeypatch, keys)
    code, out, _ = run(
        capsys, "play", "--map", str(path), "--difficulty", "0", "--seed", "1"
    )
    assert code == 0
    assert "Victory!" in out


def test_random_seed_when_none_is_given(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "auto", "--quiet")
    seed = int(out.splitlines()[0].rsplit(" ", 1)[1])
    assert 0 <= seed < 1_000_000
    assert code == 0


def test_bad_map_file(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    path = tmp_path / "bad.txt"
    path.write_text("Taille : 3\n", encoding="utf-8")
    code, out, err = run(capsys, "auto", "--map", str(path))
    assert code == 2
    assert err == "error: line 1: the dungeon must be at least 4x4\n"


def test_map_too_small_for_the_level(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    path = tmp_path / "small.txt"
    path.write_text("Taille : 4\nMonstre A : 1,1 ; 2,2 ; 3,3\n", encoding="utf-8")
    code, _, err = run(capsys, "auto", "--map", str(path), "--difficulty", "2")
    assert code == 2
    assert "needs 13" in err


def test_unknown_map_name(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(capsys, "stats", "--map", "nowhere")
    assert code == 2
    assert "no bundled map named 'nowhere'" in err


def test_a_command_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.main([])
    assert exit_info.value.code == 2


def test_python_dash_m(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "argv", ["dungeon", "maps"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("dungeon", run_name="__main__")
    assert exit_info.value.code == 0
    assert "crypt" in capsys.readouterr().out
