"""Safe AST-based mathematical expression evaluator (no eval())."""

from __future__ import annotations

import ast
import math
import operator
from collections.abc import Callable
from decimal import Decimal

MAX_EXPRESSION_LENGTH = 256
MAX_EXPONENT = 1000
MAX_RESULT_MAGNITUDE = 1e300


class ExpressionError(ValueError):
    """Raised when a mathematical expression is invalid or unsafe."""


_BINARY_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}

_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_FUNCTIONS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "round": round,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "pow": math.pow,
    "floor": math.floor,
    "ceil": math.ceil,
    "min": min,
    "max": max,
}

_CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}


def normalize_expression(expression: str) -> str:
    """Normalize display math symbols into standard Python arithmetic operators."""
    return (
        expression.strip()
        .replace("÷", "/")
        .replace("×", "*")
        .replace("−", "-")
        .replace("（", "(")
        .replace("）", ")")
        .replace("，", ",")
        .replace("^", "**")
    )


def _safe_pow(base: float, exponent: float) -> float:
    if abs(exponent) > MAX_EXPONENT:
        raise ExpressionError("指数过大，超出安全计算范围")
    if base == 0 and exponent < 0:
        raise ZeroDivisionError("零的负数次幂无意义")
    try:
        result = float(base**exponent)
    except OverflowError as exc:
        raise ExpressionError("计算结果溢出") from exc
    if isinstance(result, complex):
        raise ExpressionError("不支持复数结果")
    return result


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ExpressionError("表达式只能包含数字")
        return float(node.value)

    if isinstance(node, ast.Name):
        key = node.id.lower()
        if key in _CONSTANTS:
            return _CONSTANTS[key]
        raise ExpressionError(f"不支持的标识符：{node.id}")

    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ExpressionError("不支持的一元运算符")
        return op_fn(_eval_node(node.operand))

    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow):
            value = _safe_pow(left, right)
        else:
            op_fn = _BINARY_OPS.get(type(node.op))
            if op_fn is None:
                raise ExpressionError("不支持的二元运算符")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ZeroDivisionError("除数不能为零")
            value = op_fn(left, right)
        if math.isnan(value) or math.isinf(value) or abs(value) > MAX_RESULT_MAGNITUDE:
            raise ExpressionError("计算结果超出范围")
        return float(value)

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise ExpressionError("不支持的函数调用形式")
        fn = _FUNCTIONS.get(node.func.id.lower())
        if fn is None:
            raise ExpressionError(f"不支持的函数：{node.func.id}")
        args = [_eval_node(arg) for arg in node.args]
        try:
            value = float(fn(*args))
        except (ValueError, TypeError, OverflowError) as exc:
            raise ExpressionError(f"函数计算错误：{exc}") from exc
        if math.isnan(value) or math.isinf(value) or abs(value) > MAX_RESULT_MAGNITUDE:
            raise ExpressionError("计算结果超出范围")
        return value

    raise ExpressionError("表达式包含不允许的语法")


def evaluate_expression(expression: str) -> float:
    """Safely evaluate an arithmetic expression and return its numeric value."""
    normalized = normalize_expression(expression)
    if not normalized:
        raise ExpressionError("表达式不能为空")
    if len(normalized) > MAX_EXPRESSION_LENGTH:
        raise ExpressionError("表达式过长")

    try:
        tree = ast.parse(normalized, mode="eval")
    except SyntaxError as exc:
        raise ExpressionError("表达式语法不正确") from exc

    return _eval_node(tree)


def format_number(value: float, max_sig_digits: int = 12) -> str:
    """Format a floating-point number cleanly without binary float artifacts."""
    if value == 0:
        return "0"
    if abs(value) >= 1e12 or (0 < abs(value) < 1e-6):
        return f"{value:.{max_sig_digits - 1}g}"
    rounded = Decimal(f"{value:.{max_sig_digits}g}").normalize()
    text = format(rounded, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text
