"""Tests for the sliding puzzle pure engine."""

from __future__ import annotations

import random

import pytest

from fluent_toys.apps.puzzle.engine import SlidingPuzzle


@pytest.mark.parametrize("grid_size", [3, 4, 5])
def test_shuffle_produces_solvable_non_solved_board(grid_size: int) -> None:
    rng = random.Random(12345)
    puzzle = SlidingPuzzle(grid_size)
    for _ in range(20):
        puzzle.shuffle(rng=rng)
        assert not puzzle.is_solved()
        assert puzzle.is_solvable()
        assert puzzle.moves == 0


def test_move_and_undo_mechanics() -> None:
    puzzle = SlidingPuzzle(3)
    assert puzzle.is_solved()
    assert puzzle.empty_index == 8

    # Non-adjacent tile cannot move
    assert not puzzle.move_tile(0)
    assert puzzle.moves == 0

    # Adjacent tile moves into blank
    assert puzzle.move_tile(7)
    assert puzzle.empty_index == 7
    assert puzzle.moves == 1
    assert not puzzle.is_solved()

    # Undo restores solved state
    assert puzzle.undo()
    assert puzzle.is_solved()
    assert puzzle.moves == 0


def test_directional_moves() -> None:
    puzzle = SlidingPuzzle(3)
    # Blank at bottom-right (8); moving 'down' slides tile above blank (5) down.
    assert puzzle.move_direction("down")
    assert puzzle.empty_index == 5
    # Moving 'up' slides tile below blank (8) back up.
    assert puzzle.move_direction("up")
    assert puzzle.is_solved()
