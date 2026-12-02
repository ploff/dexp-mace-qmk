# tools — дамп прошивки SN32F24xB по SWD

Здесь лежит всё, что нужно, чтобы снять OEM-прошивку со **стоковой** DEXP Mace
(чип `HFD2201KBA` = `SN32F248B`, Cortex-M0, 64 КБ флеша, 8 КБ SRAM).

## Что внутри

| Файл | Назначение |
|---|---|
| `dump_cs1.py` | дампер: direct → SRAM-заглушка → ROM-гаджет, сверка checksum |
| `check_dump.py` | проверка готового `.bin`: checksum, вектор сброса, строки |

## Железо

- ST-Link V2 (клон подойдёт) или V2-1;
- 4 провода;
- паяльник с тонким жалом (шаг ног 0.4 мм);
- BOOT (pin 3) на GND при включении USB.

Ноги LQFP64, верхняя сторона:

| Сигнал | Нога |
|---|---|
| GND (VSS) | 57 |
| SWDIO (P3.5) | 58 |
| SWCLK (P3.6) | 59 |
| RESET (P3.7) | 60 |
| BOOT (P2.2) | 3 |

Питание: либо USB клавиатуры (от ST-Link только GND + сигналы),
либо 3.3 В от ST-Link. Одновременно не подавать.

## Установка

```bash
pipx install pyocd        # или: pip install --user pyocd
pyocd list                # проверить, что ST-Link виден
```

## Порядок

### 0. Паспорт стоковой — до вскрытия

```bash
sonixflasher -v 0c45/7040 -i | tee oem_info.txt
```

Ожидается `SN32F24XB`, `CS1`, `checksum 0x337f`. Эту сумму записать.

### 1. Тренировка на текущей (CS0) клавиатуре

Текущая плата уже CS0 — на ней прямой дамп обязан работать. Это проверяет
пайку, OpenOCD/pyOCD и весь тракт, не трогая OEM-образ.

```bash
python3 tools/dump_cs1.py --dry-run          # CPUID
python3 tools/dump_cs1.py -o qmk_dump.bin --method direct --expect 0x38e1
python3 tools/check_dump.py qmk_dump.bin --expect 0x38e1
```

Сверка с исходником:

```bash
sha256sum qmk_dump.bin qmk_firmware/.build/dexp_mace_default.bin
```

Совпало — тракт рабочий.

### 2. Дамп стоковой (CS1)

```bash
python3 tools/dump_cs1.py -o oem_dump.bin --expect 0x337f
```

Скрипт сам выберет способ:

1. **direct** — если CS0;
2. **stub** — SRAM-заглушка, основной путь для CS1;
3. **gadget** — ROM-гаджет, если SRAM исполнять нельзя.

Принудительно:

```bash
python3 tools/dump_cs1.py -o oem_dump.bin --method stub --expect 0x337f
```

### 3. Проверка

```bash
python3 tools/check_dump.py oem_dump.bin --expect 0x337f --strings
```

Совпало `0x337f` — это та же ревизия, что была на первой плате.

## Если что-то не так

| Симптом | Что делать |
|---|---|
| CPUID не читается | поменять SWCLK/SWDIO местами; `--freq 100`; проверить BOOT на GND |
| `direct` вернул мусор | это CS1, нормально — скрипт уйдёт в `stub` |
| `stub` не дошёл до `bkpt` | исполнение из SRAM запрещено; `--method gadget` |
| `gadget` не нашёл гаджет | boot ROM тоже закрыт; остаётся только stub |
| checksum не совпал | другая ревизия или сбой чтения; проверить пайку и повторить |

## Важно

- **Не понижать CS** на стоковой плате: переход CS1→CS0 стирает User ROM.
- После дампа **не прошивать** стоковую — образ нужен как эталон.
- Сохранить `.bin`, `.json` и `oem_info.txt` в трёх местах.
