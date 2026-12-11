"""Tests for safe AST mathematical expression evaluation."""

from __future__ import annotations

import pytest

from fluent_toys.apps.calculator.ai_econ_page import extract_ai_expression
from fluent_toys.apps.calculator.evaluator import (
    ExpressionError,
    evaluate_expression,
    format_number,
)


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("1 + 2 * 3", "7"),
        ("(1 + 2) × 3", "9"),
        ("10 ÷ 4", "2.5"),
        ("0.1 + 0.2", "0.3"),
        ("-5 + 12", "7"),
        ("2^10", "1024"),
        ("sqrt(81) + abs(-3)", "12"),
        ("10000 * (1 + 0.03) ** 3", "10927.27"),
    ],
)
def test_evaluate_valid_expressions(expr: str, expected: str) -> None:
    assert format_number(evaluate_expression(expr)) == expected


def test_division_by_zero() -> None:
    with pytest.raises(ZeroDivisionError):
        evaluate_expression("10 ÷ 0")


@pytest.mark.parametrize(
    "malicious",
    [
        "__import__('os').system('echo pwned')",
        "open('pyproject.toml').read()",
        "(lambda x: x)(1)",
        "2 ** 1000000",
        "[1, 2, 3]",
        "",
    ],
)
def test_rejects_unsafe_or_invalid_expressions(malicious: str) -> None:
    with pytest.raises(ExpressionError):
        evaluate_expression(malicious)


def test_extract_ai_expression() -> None:
    assert extract_ai_expression("[[[10000*(1+0.03)**3]]]") == "10000*(1+0.03)**3"
    with pytest.raises(ExpressionError):
        extract_ai_expression("[[[wrong]]]")
    with pytest.raises(ExpressionError):
        extract_ai_expression("[[[cant]]]")
    with pytest.raises(ExpressionError):
        extract_ai_expression("no brackets here")
