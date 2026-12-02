#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор VIA-определения (v3) для DEXP Mace / ARDK RKGK890.

Раскладка — обычный ANSI TKL (87 клавиш). Координаты взяты из OEM-конфигуратора
(`ogsw/KeyboardLayout.xml`, 800x300, ключи 28 px, шаг ~39.4 px) и приведены к
стандартной сетке TKL: 1u = 1, F-ряд сдвинут вниз на 0.45u, навигационный блок
начинается с 15.25u.

Матрица у Mace не совпадает с физической: в некоторых строках есть пропуски
(C12, B1, B12, B14, B16 и т.д.). Здесь перечислены только используемые
позиции — ровно 87 штук.

Запуск:
    python3 via/make_via_json.py

Результат: via/dexp_mace.json
"""

from __future__ import annotations

import json
from pathlib import Path

# Используемые колонки матрицы по физическим строкам (сверху вниз).
# Получены из keymaps/default/keymap.c: KC_NO — пропуск.
MATRIX_COLUMNS = [
    list(range(0, 13)) + [14, 15, 16],        # Esc, F1..F12, PrtSc/ScrLk/Pause
    list(range(0, 17)),                       # ` 1..0 - = Backspace | Ins/Home/PgUp
    list(range(0, 17)),                       # Tab Q..P [ ] \ | Del/End/PgDn
    list(range(0, 12)) + [13],                # Caps A..' Enter
    [0] + list(range(2, 12)) + [13, 15],      # LShift Z..M , . / RShift Up
    [0, 1, 2, 6, 10, 11, 12, 13, 14, 15, 16], # Ctrl Win Alt Space Alt Fn App Ctrl | arrows
]

# Физические позиции и ширины (в единицах 1u) для каждой строки.
# (x, w) для каждой клавиши; h пока не нужен — все клавиши 1u по высоте.
ROWS = [
    [  # F-ряд
        (0, 1), (2, 1), (3, 1), (4, 1), (5, 1),
        (6.5, 1), (7.5, 1), (8.5, 1), (9.5, 1),
        (11, 1), (12, 1), (13, 1), (14, 1),
        (15.25, 1), (16.25, 1), (17.25, 1),
    ],
    [  # цифровой ряд
        (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1),
        (7, 1), (8, 1), (9, 1), (10, 1), (11, 1), (12, 1),
        (13, 2),
        (15.25, 1), (16.25, 1), (17.25, 1),
    ],
    [  # QWERTY
        (0, 1.5),
        (1.5, 1), (2.5, 1), (3.5, 1), (4.5, 1), (5.5, 1), (6.5, 1),
        (7.5, 1), (8.5, 1), (9.5, 1), (10.5, 1), (11.5, 1), (12.5, 1),
        (13.5, 1.5),
        (15.25, 1), (16.25, 1), (17.25, 1),
    ],
    [  # ASDF
        (0, 1.75),
        (1.75, 1), (2.75, 1), (3.75, 1), (4.75, 1), (5.75, 1), (6.75, 1),
        (7.75, 1), (8.75, 1), (9.75, 1), (10.75, 1), (11.75, 1),
        (12.75, 2.25),
    ],
    [  # ZXCV
        (0, 2.25),
        (2.25, 1), (3.25, 1), (4.25, 1), (5.25, 1), (6.25, 1), (7.25, 1),
        (8.25, 1), (9.25, 1), (10.25, 1), (11.25, 1),
        (12.25, 2.75),
        (16.25, 1),
    ],
    [  # нижний ряд
        (0, 1.25), (1.25, 1.25), (2.5, 1.25),
        (3.75, 6.25),
        (10, 1.25), (11.25, 1.25), (12.5, 1.25), (13.75, 1.25),
        (15.25, 1), (16.25, 1), (17.25, 1),
    ],
]

# Дополнительный вертикальный отступ перед первым ключом строки (в 1u).
# Между F-рядом и цифровым рядом у TKL зазор ~0.45u, остальные строки идут
# с обычным шагом 1u.
ROW_Y_OFFSET = [0, 0.45, 0, 0, 0, 0]


def round_quarter(value: float) -> float:
    return round(value * 4) / 4


def build() -> dict:
    keymap = []
    total = 0

    for row_index, (columns, positions, y_offset) in enumerate(
        zip(MATRIX_COLUMNS, ROWS, ROW_Y_OFFSET)
    ):
        if len(columns) != len(positions):
            raise SystemExit(
                f"строка {row_index}: {len(columns)} матричных позиций, "
                f"но {len(positions)} физических"
            )

        entries: list = []
        cursor = 0.0

        for key_index, (column, (x, width)) in enumerate(zip(columns, positions)):
            if key_index == 0:
                if y_offset:
                    entries.append({"y": y_offset})
                if x:
                    entries.append({"x": x})
            else:
                gap = round_quarter(x - cursor)
                if gap:
                    entries.append({"x": gap})

            if width != 1:
                entries.append({"w": width})

            entries.append(f"{row_index},{column}")
            cursor = x + width
            total += 1

        keymap.append(entries)

    if total != 87:
        raise SystemExit(f"получилось {total} клавиш, ожидалось 87")

    # Проверка, что каждая позиция встречается ровно один раз.
    seen = [key for row in keymap for key in row if isinstance(key, str)]
    if len(seen) != len(set(seen)):
        raise SystemExit("дубликаты матричных позиций")
    for key in seen:
        row, column = map(int, key.split(","))
        if row >= 6 or column >= 17:
            raise SystemExit(f"позиция вне матрицы: {key}")

    return {
        "name": "DEXP Mace (VIA test)",
        "vendorId": "0x1209",
        "productId": "0x0001",
        "menus": ["qmk_rgb_matrix"],
        "matrix": {"rows": 6, "cols": 17},
        "layouts": {"keymap": keymap},
    }


def main() -> int:
    output = Path(__file__).with_name("dexp_mace.json")
    data = build()
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"записано: {output}")
    print(f"клавиш:   {sum(1 for row in data['layouts']['keymap'] for k in row if isinstance(k, str))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
