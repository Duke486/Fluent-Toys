"""Radix (base-2/8/10/16) and Base64 integer conversion utilities."""

from __future__ import annotations

import base64
from dataclasses import dataclass

RADIX_OPTIONS: dict[str, int] = {
    "二进制": 2,
    "八进制": 8,
    "十进制": 10,
    "十六进制": 16,
}


@dataclass(frozen=True)
class RadixResult:
    """Formatted representations of an integer across common bases."""

    binary: str
    octal: str
    decimal: str
    hexadecimal: str
    base64_value: str


def convert_radix(raw_text: str, source_label: str) -> RadixResult:
    """Parse an integer in `source_label` radix and format all target representations."""
    base = RADIX_OPTIONS.get(source_label)
    if base is None:
        raise ValueError(f"不支持的源进制：{source_label}")

    text = raw_text.strip().replace("_", "").replace(" ", "")
    if not text:
        raise ValueError("输入为空")

    number = int(text, base)
    sign = "-" if number < 0 else ""
    magnitude = abs(number)

    if magnitude == 0:
        b64 = base64.b64encode(b"\x00").decode("ascii")
    else:
        byte_len = (magnitude.bit_length() + 7) // 8
        raw_bytes = magnitude.to_bytes(byte_len, "big")
        b64 = f"{sign}{base64.b64encode(raw_bytes).decode('ascii')}"

    return RadixResult(
        binary=f"{sign}{bin(magnitude)[2:]}",
        octal=f"{sign}{oct(magnitude)[2:]}",
        decimal=str(number),
        hexadecimal=f"{sign}{hex(magnitude)[2:].upper()}",
        base64_value=b64,
    )
