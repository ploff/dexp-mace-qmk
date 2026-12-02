# Подсветка DEXP Mace (RKGK890)

В прошивке `v0.4` подсветка управляется через **стандартный QMK RGB
Matrix**. Включены все 50 эффектов QMK; OEM-режимы `MACE_*` больше не
компилируются (`rgb_matrix_kb.inc` оставлен только для истории).

## Управление

| Комбинация | Действие |
|---|---|
| `Fn+Scroll Lock` | следующий эффект QMK |
| `Fn+Home` | следующий цвет: белый, красный, оранжевый, жёлтый, зелёный, голубой, синий, фиолетовый |
| `Fn+↑` / `Fn+↓` | яркость + / − |
| `Fn+←` / `Fn+→` | скорость эффекта − / + |
| `Fn+W` | поменять `WASD` местами со стрелками (EEPROM) |
| `Fn+Win` | блокировка клавиши Windows (EEPROM) |
| `Fn+Esc` | вход в бутлоадер |

Режим, цвет, яркость и скорость сохраняются в EEPROM.

## Эффекты

Прошивка собирается со всеми `ENABLE_RGB_MATRIX_*`:

```text
Solid Color, Alphas Mods, Gradient Up/Down, Gradient Left/Right,
Breathing, Band Sat/Val, Band Pinwheel Sat/Val, Band Spiral Sat/Val,
Cycle All, Cycle Left/Right, Cycle Up/Down, Rainbow Moving Chevron,
Cycle Out/In, Cycle Out/In Dual, Cycle Pinwheel, Cycle Spiral,
Dual Beacon, Rainbow Beacon, Rainbow Pinwheels, Flower Blooming,
Raindrops, Jellybean Raindrops, Hue Breathing, Hue Pendulum, Hue Wave,
Pixel Rain, Pixel Flow, Pixel Fractal, Typing Heatmap, Digital Rain,
Solid Reactive Simple/Reactive/Wide/Multi Wide/Cross/Multi Cross/
Nexus/Multi Nexus, Splash, Multi Splash, Solid Splash, Solid Multi Splash,
Starlight, Starlight Smooth, Starlight Dual Hue, Starlight Dual Sat,
Riverflow
```

`Fn+Scroll Lock` и VIA-меню `Lighting` используют один и тот же список.

## Как это устроено

- 6 строк подсветки, по три канала на строку — 18 строковых пинов;
- 17 общих колонок с клавиатурной матрицей: `C12…C0`, `C15`, `B15`,
  `B13`, `B12`;
- строки — низковольтные ключи `J3Y` (S8050, NPN), колонки — `QX`
  (`2TY`, S8550, PNP);
- `SOFTWARE_PWM` обязателен: на колонках `B12/B13/B15` нет аппаратного
  ШИМ, без софтверного правый блок не горит;
- порядок в массиве — **R, B, G** (так ожидает драйвер `sn32f2xx`).

Финальная карта (проверена на живой плате):

| Ряд | Ноги U4 | QMK |
|---|---|---|
| F | 25, 26, 27 | A8, A9, A10 |
| цифры | 28, 29, 30 | A11, A12, A13 |
| QWERTY | 31, 32, 34 | A14, A15, B0 |
| ASDF | 35, 36, 37 | B1, B2, B3 |
| ZXCV | 38, 39, 41 | B4, B7, B5 |
| нижний | 51, 48, 44 | D3, B14, B10 |

```c
#define SN32F2XX_RGB_MATRIX_ROW_PINS \
    { A8, A9, A10, A11, A12, A13, A14, A15, B0, B1, B2, B3, B4, B7, B5, D3, B14, B10 }

#define SN32F2XX_RGB_MATRIX_ROWS 6
#define SN32F2XX_RGB_MATRIX_COLS 17
#define SN32F2XX_PWM_CONTROL SOFTWARE_PWM

/* Невыбранные строки матрицы прижаты к высокому уровню, чтобы нажатая
 * клавиша не могла утянуть общую колонку вниз и открыть PNP-ключ. */
#define MATRIX_UNSELECT_DRIVE_HIGH
```

## Индикаторы

Три индикатора — `Caps1`, `Scr1`, `Win1` — это R/B/G-каналы свободного
узла `[0, 13]` (колонка `C15`, строка F). Общий анод трёх светодиодов
идёт на `C15`, катоды — через NPN `J3Y` (`Q1`/`Q7`/`Q13`) на пины
`A8`/`A9`/`A10`.

| Индикатор | Канал | Пин MCU |
|---|---|---|
| Scroll Lock | R | A8 (25) |
| Caps Lock | G | A10 (27) |
| Win Lock | B | A9 (26) |

В прошивке это 88-й светодиод RGB Matrix. `rgb_matrix_indicators_user()`
выставляет его каналы по `host_keyboard_led_state()` и `win_locked`,
поэтому эффекты подсветки индикаторы не перезаписывают.

При выключении подсветки (`All Off` в VIA) QMK выбирает эффект 0,
пропускает оба хука индикаторов и перестаёт флашить буфер. Поэтому
`housekeeping_task_user()` дополнительно перерисовывает LED 87 и сам
вызывает `rgb_matrix_update_pwm_buffers()`: индикаторы продолжают
работать при полностью выключенной подсветке. Во время USB suspend это
не делается — там подсветка выключена намеренно.

## VIA

VIA-сборка (`-km via`) использует кастомное меню `Lighting` из
`via/dexp_mace.json`: стандартное меню VIA отстаёт от прошивки, в нём нет
Flower Blooming, Starlight и Riverflow, а после Rainbow Pinwheels ID
эффектов смещаются. Меню из release-архива содержит полный список и
правильные значения.

## Мерцание и яркость

В `v0.3.1` частота таймера драйвера поднята до **1 048 576 Гц**. Полный
цикл обновления 18 каналов — ~228 Гц вместо ~28 Гц, мерцание не видно.
Патч: `qmk/patches/0001-sn32f2xx-shared-matrix.patch`.

Максимальная яркость ограничена аппаратно. Драйвер перебирает 18 каналов
последовательно, поэтому каждый цвет горит 1/18 времени. Попытка
включать три цвета строки одновременно упирается в токозадающий ключ
колонки: три диода просаживают ток, синий диод тускнеет — белый уходит в
оранжевый, синий — в белый, а суммарная яркость не растёт. Поэтому такой
режим не включён.

## Известные проблемы

- Максимальная яркость ниже, чем на рекламных фото: ограничение
  аппаратное (см. выше).
- VIA на Linux требует udev-правило для raw-HID
  (`via/70-dexp-mace-via.rules`). Номер файла должен быть меньше 73 —
  `TAG+="uaccess"` из `99-*` применяется позже встроенного `uaccess` и не
  даёт ACL.
- VIA может подтормаживать при сохранении: SN32 + raw HID.
- `rgb_matrix_kb.inc` с OEM-эффектами больше не компилируется.

## Исходники

```text
qmk/keyboards/dexp/mace/config.h          пины, 88 LED, параметры RGB Matrix
qmk/keyboards/dexp/mace/keyboard.json     матрица, раскладка, 50 эффектов
qmk/keyboards/dexp/mace/keymaps/default/keymap.c  Fn, Win Lock
qmk/keyboards/dexp/mace/keymaps/via/keymap.c      то же + VIA
qmk/patches/0001-sn32f2xx-shared-matrix.patch     патч драйвера
```
