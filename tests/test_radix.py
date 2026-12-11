"""Tests for radix and Base64 conversion."""

from __future__ import annotations

import pytest

from fluent_toys.apps.calculator.radix import convert_radix


def test_radix_conversion_positive_and_prefixes() -> None:
    res = convert_radix("255", "十进制")
    assert res.binary == "11111111"
    assert res.octal == "377"
    assert res.decimal == "255"
    assert res.hexadecimal == "FF"
    assert res.base64_value == "/w=="

    res_hex = convert_radix("0xFF", "十六进制")
    assert res_hex == res


def test_radix_conversion_zero_and_negative() -> None:
    zero = convert_radix("0", "十进制")
    assert zero.binary == "0"
    assert zero.hexadecimal == "0"
    assert zero.base64_value == "AA=="

    neg = convert_radix("-16", "十进制")
    assert neg.binary == "-10000"
    assert neg.octal == "-20"
    assert neg.hexadecimal == "-10"
    assert neg.base64_value == "-EA=="


def test_radix_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        convert_radix("", "十进制")
    with pytest.raises(ValueError):
        convert_radix("102", "二进制")
