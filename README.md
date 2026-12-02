# SonixQMK для DEXP Mace

**Версия:** `v1.0` · [История изменений](CHANGELOG.md)

Готовая прошивка QMK для клавиатуры **DEXP Mace (RKGK890)**, она же
**ARDOR Wakizashi** (по `device.xml`). 87 клавиш, TKL, per-key RGB.

# Характеристики

- MCU: **HFD2201KBA aka SONiX SN32F248B**, LQFP64, 64 KB flash, 8 KB RAM
- Матрица: **6 строк × 17 колонок**, `COL2ROW`
- Подсветка: **6 × 17 RGB Matrix**, 87 клавишных светодиодов + 3 индикатора
  (`Caps`/`Scroll`/`Win`), драйвер `sn32f2xx` (нужен патч из `qmk/patches/`)
- USB: `1209:0001`
- Bootloader: `0c45:7040` (Sonix ISP), вход через `Fn+Esc` или замыкание третьего пина на землю

## Что работает

- ✅ Все клавиши, матрица 6×17.
- ✅ Мультимедиа-клавиши в `Fn`-строке как в оригинале.
- ✅ **Все 50 стандартных эффектов QMK RGB Matrix** — цвет, яркость,
  скорость и режим управляются с клавиатуры и из VIA.
- ✅ **Индикаторы `Caps Lock` / `Scroll Lock` / `Win Lock`** — отдельные
  одноцветные светодиоды на общем узле `[0, 13]` (колонка `C15`), больше
  не горят вместе с подсветкой и работают даже в режиме `All Off`.
- ✅ `Fn+Win` — блокировка клавиши Windows с сохранением в EEPROM.
- ✅ `Fn+W` — обмен `WASD` со стрелками, состояние сохраняется в EEPROM.
- ✅ `Fn+Esc` — вход в бутлоадер.
- ✅ Мерцание подсветки убрано: частота драйвера 1 МГц, полный цикл
  18 каналов ~228 Гц.

## Известные проблемы

- Максимальная яркость ограничена аппаратно: драйвер перебирает
  18 каналов последовательно (каждый цвет 1/18 времени), включение трёх
  цветов сразу просаживает токозадающий ключ колонки и сдвигает цвет.
  Подробнее — в [docs/lighting.md](docs/lighting.md).
- VIA может подтормаживать при сохранении: это SN32 + raw HID.
- Для VIA на Linux нужно udev-правило (см. выше).
- Файл `qmk/keyboards/dexp/mace/rgb_matrix_kb.inc` с OEM-эффектами
  оставлен для истории, но не компилируется.

## Fn-клавиши

`Fn`-слой повторяет оригинал:  

| Комбинация | Действие | QMK-код |
|---|---|---|
| `Fn+F1` | Этот компьютер | `KC_MYCM` |
| `Fn+F2` | Запуск браузера | `KC_WHOM` |
| `Fn+F3` | Почта | `KC_MAIL` |
| `Fn+F4` | Проигрыватель | `KC_MSEL` |
| `Fn+F5` | Предыдущий трек | `KC_MPRV` |
| `Fn+F6` | Следующий трек | `KC_MNXT` |
| `Fn+F7` | Воспроизведение/пауза | `KC_MPLY` |
| `Fn+F8` | Остановка | `KC_MSTP` |
| `Fn+F9` | Громкость + | `KC_VOLU` |
| `Fn+F10` | Громкость − | `KC_VOLD` |
| `Fn+F11` | Отключение звука | `KC_MUTE` |
| `Fn+F12` | Калькулятор | `KC_CALC` |
| `Fn+Scroll Lock` | Следующий эффект QMK | `RM_NEXT` |
| `Fn+Home` | Цвет подсветки | `MACE_COLOR_NEXT` |
| `Fn+↑` / `Fn+↓` | Яркость + / − | `RM_VALU` / `RM_VALD` |
| `Fn+←` / `Fn+→` | Скорость − / + | `RM_SPDD` / `RM_SPDU` |
| `Fn+W` | Поменять `WASD` и стрелки | `MACE_WASD_SWAP` |
| `Fn+Win` | Блокировка клавиши Windows | `MACE_WIN_LOCK` |
| `Fn+Esc` | Бутлоадер | `QK_BOOT` |

## Индикаторы

Три индикатора — это R/B/G-каналы свободного узла `[0, 13]` (колонка
`C15`, строка F). Катоды идут через NPN-транзисторы `J3Y`
(`Q1`/`Q7`/`Q13`) на `A8`/`A9`/`A10`; общий анод — на `C15`.
В прошивке они добавлены как 88-й светодиод RGB Matrix:

| Индикатор | Канал | Пины MCU |
|---|---|---|
| `Scroll Lock` | R | `A8` (pin 25) |
| `Caps Lock` | G | `A10` (pin 27) |
| `Win Lock` | B | `A9` (pin 26) |

Управление — `rgb_matrix_indicators_user()`; режимы QMK их не
перезаписывают.

## VIA

Стандартное меню VIA не используется, потому что его список эффектов
отстаёт от прошивки.

### Как пользоваться

1. Прошить `firmware/dexp_mace_via.bin`
2. Открыть <https://usevia.app> в любом Chromium браузере.
3. Шестерёнка → **Show Design tab**.
4. **Design** → **Load Draft Definition** → `via/dexp_mace.json`.
5. **Configure** → выбрать клавиатуру.

#### udev правило для линуксов

Если VIA видит клавиатуру, но пишет «does not seem to respond like a
VIA-enabled keyboard», Chromium не может открыть raw-HID узел
(`usage page 0xFF60`).  
Нужно установить правило:

```bash
sudo cp via/70-dexp-mace-via.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=hidraw
```

Затем отключить/подключить клавиатуру и перезагрузить страницу VIA.
Проверить, что всё работает:

```bash
getfacl -p /dev/hidraw3      # устройство может отличаться
```

Важно: номер файла должен оставаться **меньше 73**. Встроенный `uaccess`
запускается из `73-seat-late.rules`, поэтому правило вида `99-*` с
`TAG+="uaccess"` тег ставит, а ACL не выдаёт — и без `chmod 666` VIA снова
не видит raw-HID после переподключения. Подробнее — в
[via/README.md](via/README.md).

## Карта подсветки

| Ряд | Ноги U4 | QMK |
|---|---|---|
| F | 25, 26, 27 | A8, A9, A10 |
| цифры | 28, 29, 30 | A11, A12, A13 |
| QWERTY | 31, 32, 34 | A14, A15, B0 |
| ASDF | 35, 36, 37 | B1, B2, B3 |
| ZXCV | 38, 39, 41 | B4, B7, B5 |
| нижний | 51, 48, 44 | D3, B14, B10 |

Обязателен `SOFTWARE_PWM` — без него правый блок (`B12/B13/B15`) не
горит. Подробности — в [docs/lighting.md](docs/lighting.md).

## Матрица

```text
rows: D11 D10 D9 D8 D7 D6
cols: C12 C11 C10 C9 C8 C7 C6 C5 C4 C3 C2 C1 C0 C15 B15 B13 B12
```

Подробнее: [docs/matrix.md](docs/matrix.md).

## Сборка

Нужен форк **SonixQMK** (ветка `sn32_develop` или совместимая): в обычном
QMK нет SN32F248B и драйвера `sn32f2xx`.

```bash
cp -r qmk/keyboards/dexp/mace  <qmk_firmware>/keyboards/dexp/mace
cd <qmk_firmware>
git apply /path/to/qmk/patches/0001-sn32f2xx-shared-matrix.patch
qmk compile -kb dexp/mace -km default
qmk compile -kb dexp/mace -km via
```

Патч обязателен: без него при нажатии клавиши её столбец будет вспыхивать
на полной яркости.

## Процесс прошивки

1. Войти в bootloader:
   - из QMK: **`Fn+Esc`**;
   - на стоковой: **замкнуть третий пин на землю**, подключить к компьютеру, подержать 1–2 с.

<p align="center">
<img src="tools/enterbl.jpg" alt="into the bootloader" width="400" />
</p>

2. Проверить что бутлоадер определяется: `lsusb | grep 0c45`.
3. Прошить:

```bash
sonixflasher -v 0c45/7040 -f firmware/dexp_mace_via.bin
```

Или готовым скриптом (нужен `sonixflasher` в `PATH`); по умолчанию он
прошивает VIA-сборку, другой файл можно передать аргументом:

```bash
./tools/flash.sh   # без указания пути к прошивке прошьётся VIA версия
./tools/flash.sh firmware/dexp_mace_default.bin
```

### Прошивка через P2 (не проверялась)

P2 — четырёхконтактная тестовая площадка для SWD.
Через неё можно проверить связь с MCU, снять дамп прошивки и восстановить плату, если USB-загрузчик недоступен.

| Контакт | Сигнал | Нога на чипе |
|---|---|---|
| `P2.1` | **GND** | 57 |
| `P2.2` | **SWCLK** | 59 |
| `P2.3` | **SWDIO** | 58 |
| `P2.4` | **RESET** | 60 |

- `P2` даёт доступ к CPU и флешу, но здесь готового flash-алгоритма для SN32F248B нет.
- `tools/dump_cs1.py` умеет **читать** флеш, но не писать.

Если у тебя есть OpenOCD/pyOCD с поддержкой флеша SN32F248B, образ пишется на адрес `0x00000000`, после чего проверяется Sonix-checksum. Шаблон команды:

  ```bash
  openocd -f interface/stlink.cfg \
    -c "transport select hla_swd" \
    -c "adapter speed 200" \
    -f target/cortex_m.cfg \
    -c "init; halt; program qmk_firmware/.build/dexp_mace_default.bin 0x00000000 verify; reset; shutdown"
  ```

Команда сработает только при наличии в OpenOCD flash-драйвера для SN32F248B. Без него используй Sonix ISP.

## Файлы

```text
firmware/                         default + VIA прошивки (.bin/.hex)
via/                              VIA-определение, скрипт, udev-правило
qmk/keyboards/dexp/mace/          исходники QMK-клавиатуры
  config.h                        пины, 88 LED, параметры RGB Matrix
  keyboard.json                   матрица, раскладка, 50 QMK-эффектов
  keymaps/default/keymap.c        раскладка, Fn, Win Lock
  keymaps/via/keymap.c            то же + VIA
  rgb_matrix_kb.inc               старые OEM-эффекты (не компилируется)
qmk/patches/                      патч драйвера sn32f2xx
tools/flash.sh                    прошивка одной командой
tools/dump_cs1.py                 дамп OEM-прошивки по SWD
tools/check_dump.py               проверка дампа
docs/matrix.md                    карта матрицы
docs/lighting.md                  RGB, индикаторы, методика
```

## Лицензия

GPLv3 — см. [LICENSE](LICENSE).
