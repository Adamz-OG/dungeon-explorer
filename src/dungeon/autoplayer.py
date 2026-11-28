"""Automatic players: a breadth-first planner and a random walker.

The planner only uses what a human sees on screen (the :class:`View`) and
remembers the previous turns. Each turn it walks one step along a shortest
path, found by breadth-first search, towards the nearest cell that may hold a
treasure (or a medical kit), and it avoids the dangers it knows about.
"""

from __future__ import annotations

import random
from collections import deque
from collections.abc import Iterable
from typing import Protocol

from dungeon.game import View
from dungeon.geometry import ALL_AROUND, Direction, Position, all_cells, inside, shift
from dungeon.geometry import neighbors as cells_around


class Player(Protocol):
    """Anything that picks the next move from what the player sees."""

    def choose(self, view: View) -> Direction:
        """Return the next move."""
        ...  # pragma: no cover


def first_step(
    size: int,
    start: Position,
    targets: Iterable[Position],
    blocked: Iterable[Position] = (),
) -> Direction | None:
    """Return the first move of a shortest path to the nearest target.

    The breadth-first search starts from ``start`` and never enters a blocked
    cell. Each reached cell remembers the first move of the path that found
    it. Ties go to the first direction in the order up, down, left, right.
    Return ``None`` if no target can be reached.
    """
    goals = set(targets) - {start}
    seen = {start} | set(blocked)
    first: dict[Position, Direction] = {}
    queue: deque[Position] = deque()
    for direction in Direction:
        cell = shift(start, direction.value)
        if inside(cell, size) and cell not in seen:
            seen.add(cell)
            first[cell] = direction
            queue.append(cell)
    while queue:
        cell = queue.popleft()
        if cell in goals:
            return first[cell]
        for direction in Direction:
            nxt = shift(cell, direction.value)
            if inside(nxt, size) and nxt not in seen:
                seen.add(nxt)
                first[nxt] = first[cell]
                queue.append(nxt)
    return None


class AutoPlayer:
    """Shortest path to the nearest possible treasure, avoiding known dangers.

    The dangers are the monsters, the traps found from the warnings and the
    cells where a moving monster could strike a deadly blow next turn. When
    no path avoids them all, the player accepts more risk, level by level.
    """

    def __init__(self) -> None:
        """Start with an empty memory."""
        self.visited: set[Position] = set()
        self.safe: set[Position] = set()
        self.traps: set[Position] = set()
        self.clues: dict[Position, int] = {}
        self.open_clues: set[Position] = set()
        self.empty: set[Position] = set()

    def observe(self, view: View) -> None:
        """Remember what the player sees this turn."""
        here = view.player
        self.visited.add(here)
        if here not in self.clues:
            self.clues[here] = view.nearby_traps
            self.open_clues.add(here)
        occupied = set(view.monsters) | set(view.kits)
        self.safe |= occupied | {here}
        self.empty |= occupied | {here}
        self._deduce(view.size)

    def _deduce(self, size: int) -> None:
        """Mark cells as safe or trapped from the warnings, like in Minesweeper.

        A warning that counts ``n`` traps around a visited cell settles its
        unknown neighbors when ``n`` traps are already known there (the others
        are safe) or when exactly ``n`` neighbors are still unknown (they are
        all traps). Settled warnings are dropped; the others are checked again
        until nothing changes.
        """
        changed = True
        while changed:
            changed = False
            for cell in sorted(self.open_clues):
                around = cells_around(cell, size, ALL_AROUND)
                unknown = [
                    c for c in around if c not in self.safe and c not in self.traps
                ]
                known = sum(c in self.traps for c in around)
                if known == self.clues[cell]:
                    self.safe.update(unknown)
                elif known + len(unknown) == self.clues[cell]:
                    self.traps.update(unknown)
                else:
                    continue
                self.open_clues.discard(cell)
                changed = changed or bool(unknown)

    def suspects(self, size: int) -> set[Position]:
        """Unknown cells next to a warning: one of them may be a trap."""
        return {
            cell
            for clue in self.open_clues
            for cell in cells_around(clue, size, ALL_AROUND)
            if cell not in self.safe and cell not in self.traps
        }

    def targets(self, view: View) -> set[Position]:
        """Visible treasures, or every cell that may hide one, plus the kits."""
        if view.treasures:
            goals = set(view.treasures)
        else:
            unseen = set(all_cells(view.size)) - self.empty - self.traps
            goals = unseen - set(view.monsters)
        return goals | set(view.kits)

    def caution_levels(self, view: View) -> list[set[Position]]:
        """Cells to avoid, from the most careful plan to the least careful.

        1. monsters, known or suspected traps, and cells where a moving monster
           could attack with a blow that would kill;
        2. monsters and traps only;
        3. traps only (fighting a monster is better than a trap);
        4. known traps only.
        """
        monsters = set(view.monsters)
        risky = self.traps | self.suspects(view.size)
        deadly = {cell for cell, hit in view.threats.items() if hit >= view.hp}
        return [monsters | risky | deadly, monsters | risky, risky, set(self.traps)]

    def choose(self, view: View) -> Direction:
        """Observe the view, then return the first move of the safest plan."""
        self.observe(view)
        goals = self.targets(view)
        for blocked in self.caution_levels(view):
            direction = first_step(view.size, view.player, goals, blocked)
            if direction is not None:
                return direction
        return self._any_move(view)

    def _any_move(self, view: View) -> Direction:
        legal = view.legal_moves()
        untrapped = [d for d in legal if shift(view.player, d.value) not in self.traps]
        return (untrapped or legal)[0]


class RandomWalker:
    """Baseline player: a random move that stays inside the dungeon."""

    def __init__(self, seed: int) -> None:
        """Use its own random generator, separate from the game's."""
        self._rng = random.Random(seed)

    def choose(self, view: View) -> Direction:
        """Return a random legal move."""
        return self._rng.choice(view.legal_moves())
