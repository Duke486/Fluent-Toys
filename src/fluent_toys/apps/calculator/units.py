"""Complete base-unit conversion engine supporting all unit pairs per category."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .evaluator import format_number


@dataclass(frozen=True)
class UnitCategory:
    """A physical quantity category where every unit converts via a canonical base unit."""

    name: str
    units: tuple[str, ...]
    # Maps unit_name -> (to_base, from_base)
    converters: dict[str, tuple[Callable[[float], float], Callable[[float], float]]]


def _linear(factor: float) -> tuple[Callable[[float], float], Callable[[float], float]]:
    return (lambda v, f=factor: v * f, lambda v, f=factor: v / f)


UNIT_CATEGORIES: tuple[UnitCategory, ...] = (
    UnitCategory(
        name="温度",
        units=("摄氏度", "华氏度", "开尔文"),
        converters={
            "摄氏度": (lambda c: c, lambda c: c),
            "华氏度": (lambda f: (f - 32.0) * 5.0 / 9.0, lambda c: c * 9.0 / 5.0 + 32.0),
            "开尔文": (lambda k: k - 273.15, lambda c: c + 273.15),
        },
    ),
    UnitCategory(
        name="长度",
        units=("米", "厘米", "毫米", "公里", "英寸", "英尺", "英里"),
        converters={
            "米": _linear(1.0),
            "厘米": _linear(0.01),
            "毫米": _linear(0.001),
            "公里": _linear(1000.0),
            "英寸": _linear(0.0254),
            "英尺": _linear(0.3048),
            "英里": _linear(1609.344),
        },
    ),
    UnitCategory(
        name="面积",
        units=("平方米", "平方厘米", "平方公里", "公顷", "平方英尺", "英亩"),
        converters={
            "平方米": _linear(1.0),
            "平方厘米": _linear(1e-4),
            "平方公里": _linear(1e6),
            "公顷": _linear(1e4),
            "平方英尺": _linear(0.09290304),
            "英亩": _linear(4046.8564224),
        },
    ),
    UnitCategory(
        name="体积",
        units=("升", "毫升", "立方米", "加仑(美)", "立方厘米"),
        converters={
            "升": _linear(1.0),
            "毫升": _linear(0.001),
            "立方米": _linear(1000.0),
            "加仑(美)": _linear(3.785411784),
            "立方厘米": _linear(0.001),
        },
    ),
    UnitCategory(
        name="重量",
        units=("千克", "克", "毫克", "吨", "磅", "盎司"),
        converters={
            "千克": _linear(1.0),
            "克": _linear(0.001),
            "毫克": _linear(1e-6),
            "吨": _linear(1000.0),
            "磅": _linear(0.45359237),
            "盎司": _linear(0.028349523125),
        },
    ),
    UnitCategory(
        name="速度",
        units=("米每秒", "公里每小时", "英里每小时", "节"),
        converters={
            "米每秒": _linear(1.0),
            "公里每小时": _linear(1.0 / 3.6),
            "英里每小时": _linear(0.44704),
            "节": _linear(1852.0 / 3600.0),
        },
    ),
    UnitCategory(
        name="压力",
        units=("帕斯卡", "千帕", "巴", "标准大气压", "毫米汞柱"),
        converters={
            "帕斯卡": _linear(1.0),
            "千帕": _linear(1000.0),
            "巴": _linear(100000.0),
            "标准大气压": _linear(101325.0),
            "毫米汞柱": _linear(133.322387415),
        },
    ),
    UnitCategory(
        name="能量",
        units=("焦耳", "千焦", "千卡", "千瓦时", "电子伏特"),
        converters={
            "焦耳": _linear(1.0),
            "千焦": _linear(1000.0),
            "千卡": _linear(4184.0),
            "千瓦时": _linear(3.6e6),
            "电子伏特": _linear(1.602176634e-19),
        },
    ),
)

CATEGORY_BY_NAME: dict[str, UnitCategory] = {cat.name: cat for cat in UNIT_CATEGORIES}


def convert_unit(category_name: str, value: float, unit_from: str, unit_to: str) -> float:
    """Convert `value` between any two units in the same category."""
    category = CATEGORY_BY_NAME.get(category_name)
    if category is None:
        raise ValueError(f"未知换算类别：{category_name}")
    if unit_from not in category.converters or unit_to not in category.converters:
        raise ValueError(f"不支持的单位转换：{unit_from} -> {unit_to}")
    if unit_from == unit_to:
        return value

    to_base, _ = category.converters[unit_from]
    _, from_base = category.converters[unit_to]
    return from_base(to_base(value))


def format_converted_value(value: float) -> str:
    """Format converted physical values cleanly."""
    return format_number(value, max_sig_digits=10)
