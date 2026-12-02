# DEXP Mace (RKGK890)

Custom QMK firmware for the **DEXP Mace** (RKGK890), also sold as
**ARDOR Wakizashi**. 87-key TKL with per-key RGB.

* MCU: SONiX **SN32F248B** (HFD2201KBA), LQFP64, 64 KB flash / 8 KB RAM
* Matrix: 6 rows × 17 columns, `COL2ROW`
* Lighting: 6 × 17 shared-matrix RGB, `sn32f2xx` driver, 87 LEDs
* USB: `1209:0001`, device name “DEXP Mace”
* Bootloader: Sonix ISP `0c45:7040` — `Fn+Esc` (`QK_BOOT`) or BOOT pin to GND

## Matrix

```text
rows: D11 D10 D9 D8 D7 D6
cols: C12 C11 C10 C9 C8 C7 C6 C5 C4 C3 C2 C1 C0 C15 B15 B13 B12
```

The right-hand columns are `B15` (PrtSc/Ins/Del/Left), `B13`
(ScrLk/Home/End/Up/Down) and `B12` (Pause/PgUp/PgDn/Right).
`B14` is not connected to the matrix.

## Lighting

The firmware uses the standard QMK RGB Matrix effect set (all 50 effects).
The OEM 19-mode effect file is kept for reference but is no longer compiled.

```text
Fn+Scroll Lock  next mode
Fn+Home         next colour
Fn+Up / Down    brightness
Fn+Left / Right speed
Fn+W            swap WASD with arrows
Fn+Win          lock the Windows key
```

The Caps Lock, Scroll Lock and Win Lock LEDs are driven as the R/B/G
channels of the otherwise unused `(row 0, C15)` matrix node (RGB matrix
LED 87), matching the OEM shared-matrix wiring.

They stay active when the backlight is off (`All Off` in VIA, or
`rgb_matrix_disable()`): the keymap redraws LED 87 from
`housekeeping_task_user()` and flushes the driver itself, because QMK
skips the indicator hooks for effect 0. The Windows lock state persists
in EEPROM, so the blue LED comes back after a replug if the lock is on.

The RGB channel pins are the verified shared-matrix wiring. If the LEDs
stay dark, adjust `SN32F2XX_RGB_MATRIX_ROW_PINS` in `config.h`; the release
docs contain the full procedure.

## Layout

Standard ANSI TKL. `Fn+Esc` enters the bootloader. `Fn+F1…F12` follow the
original key legends: This PC, browser, mail, media player, previous/next,
play/pause, stop, volume +/−, mute, calculator. See
`keymaps/default/keymap.c`.

## Build

```bash
qmk compile -kb dexp/mace -km default
```

Requires the SonixQMK fork (`sn32_develop` or compatible); mainline QMK does
not have the SN32F248B port or the `sn32f2xx` LED driver.
