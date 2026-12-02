#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_dump.py — проверка дампа прошивки SN32F24xB.

Считает контрольную сумму Sonix (сумма 16-битных LE-слов, младшие 16 бит),
проверяет вектор сброса, ищет подозрительные области и печатает строки.

Использование:
    python3 tools/check_dump.py oem_dump.bin
    python3 tools/check_dump.py oem_dump.bin --expect 0x337f
    python3 tools/check_dump.py oem_dump.bin --strings
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

FLASH_SIZE = 0x10000
EXPECTED_DEFAULT = 0x337F


def sonix_checksum(data: bytes) -> int:
    total = 0
    n = len(data) & ~1
    for i in range(0, n, 2):
        total += data[i] | (data[i + 1] << 8)
    return total & 0xFFFF


def main() -> int:
    ap = argparse.ArgumentParser(description="Проверка дампа прошивки SN32F24xB")
    ap.add_argument("file", help="файл образа")
    ap.add_argument("--expect", type=lambda s: int(s, 0), default=EXPECTED_DEFAULT,
                    help="ожидаемая контрольная сумма (по умолчанию 0x337f)")
    ap.add_argument("--strings", action="store_true",
                    help="показать найденные строки")
    args = ap.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"нет файла: {path}", file=sys.stderr)
        return 2

    data = path.read_bytes()
    print(f"файл:      {path}")
    print(f"размер:    {len(data)} байт"
          + ("" if len(data) == FLASH_SIZE else f"  (ожидалось {FLASH_SIZE})"))
    print(f"sha256:    {hashlib.sha256(data).hexdigest()}")

    ck = sonix_checksum(data)
    print(f"checksum:  0x{ck:04x}  (ожидалось 0x{args.expect:04x})  "
          + ("OK" if ck == args.expect else "НЕ СОВПАЛО"))

    if len(data) >= 8:
        sp = int.from_bytes(data[0:4], "little")
        pc = int.from_bytes(data[4:8], "little")
        print(f"SP:        0x{sp:08x}"
              + ("  OK" if 0x20000000 <= sp <= 0x20002000 else "  подозрительно"))
        print(f"reset PC:  0x{pc:08x}"
              + ("  OK" if (pc & 1) and (pc & ~1) < FLASH_SIZE else "  подозрительно"))

    zero = data.count(0x00)
    ff = data.count(0xFF)
    print(f"0x00:      {zero} ({zero * 100 / max(len(data), 1):.1f}%)")
    print(f"0xFF:      {ff} ({ff * 100 / max(len(data), 1):.1f}%)")

    if args.strings:
        print("\nстроки:")
        for m in re.finditer(rb"[\x20-\x7e]{5,}", data):
            s = m.group().decode("ascii", "replace")
            if len(s) >= 5:
                print(f"  0x{m.start():05x}  {s}")

    return 0 if ck == args.expect else 1


if __name__ == "__main__":
    sys.exit(main())
