"""Tests for base-unit conversion across every unit pair in every category."""

from __future__ import annotations

import math

import pytest

from fluent_toys.apps.calculator.units import UNIT_CATEGORIES, convert_unit


def test_all_unit_pairs_round_trip() -> None:
    for category in UNIT_CATEGORIES:
        for unit_a in category.units:
            for unit_b in category.units:
                forward = convert_unit(category.name, 42.5, unit_a, unit_b)
                backward = convert_unit(category.name, forward, unit_b, unit_a)
                assert math.isclose(backward, 42.5, rel_tol=1e-7, abs_tol=1e-7), (
                    f"{category.name}: {unit_a} <-> {unit_b} failed round-trip"
                )


def test_known_physical_conversions() -> None:
    assert math.isclose(convert_unit("温度", 0, "摄氏度", "华氏度"), 32.0)
    assert math.isclose(convert_unit("温度", 100, "摄氏度", "开尔文"), 373.15)
    assert math.isclose(convert_unit("重量", 2.5, "千克", "克"), 2500.0)
    assert math.isclose(convert_unit("长度", 1, "英里", "米"), 1609.344)
    assert math.isclose(convert_unit("压力", 1, "标准大气压", "巴"), 1.01325)
    assert math.isclose(convert_unit("能量", 1, "千瓦时", "焦耳"), 3.6e6)


def test_unknown_category_or_unit_raises() -> None:
    with pytest.raises(ValueError):
        convert_unit("不存在", 1, "米", "公里")
    with pytest.raises(ValueError):
        convert_unit("长度", 1, "米", "不存在")
