#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dump_cs1.py — дампер прошивки SN32F24xB (HFD2201KBA) по SWD.

Зачем этот файл
---------------
На стоковых платах DEXP Mace / ARDOR Wakizashi стоит Code Security CS1.
По USB прошивку снять нельзя: в ISP-протоколе Sonix нет команды чтения.
По SWD при CS1 запрещено чтение User ROM. Но CPU под защитой всё равно
может читать флеш инструкцией LDR — запрещён только доступ по SWD.

Отсюда три способа, в порядке автоматического выбора:

  1. direct  — обычный dump_image. Работает только на CS0.
  2. stub    — крошечная программа в SRAM копирует флеш в SRAM,
               а SRAM по SWD читается свободно. Основной путь для CS1.
  3. gadget  — пара инструкций из boot ROM (ldr r0,[r1]; bx lr),
               по одному слову. Медленно, но работает, если SRAM
               исполнять нельзя.

Проверка результата — контрольная сумма Sonix: сумма 16-битных
little-endian слов по всему образу, младшие 16 бит. Для стоковой
Mace ожидается 0x337f (см. `sonixflasher -i`).

Использование
-------------
    pipx install pyocd          # или pip install --user pyocd
    python3 tools/dump_cs1.py -o oem_dump.bin

    # тренировка на текущей (уже CS0) клавиатуре:
    python3 tools/dump_cs1.py -o qmk_dump.bin --method direct --expect 0

    # только проверить связь и CPUID, ничего не читать:
    python3 tools/dump_cs1.py --dry-run

Подключение (ноги LQFP64, верхняя сторона)
------------------------------------------
    ST-Link GND   -> 57 (VSS)
    ST-Link SWCLK -> 59 (P3.6)
    ST-Link SWDIO -> 58 (P3.5)
    ST-Link RESET -> 60 (P3.7)   (необязательно)
    BOOT (pin 3)  -> GND на момент включения USB

Питание: либо USB клавиатуры (тогда от ST-Link только GND + сигналы),
либо 3.3 В от ST-Link. Одновременно не подавать.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# --------------------------------------------------------------------------
# Константы
# --------------------------------------------------------------------------

FLASH_BASE = 0x00000000
FLASH_SIZE = 0x10000          # 64 KB, 1024 страницы
SRAM_BASE = 0x20000000
SRAM_SIZE = 0x2000            # 8 KB
STUB_ADDR = SRAM_BASE         # заглушка
BUF_ADDR = SRAM_BASE + 0x400  # буфер, 1 KB
BOOT_ROM_BASE = 0x1FFF0000
BOOT_ROM_SIZE = 0xC00         # 3 KB
CPUID_ADDR = 0xE000ED00
CPUID_M0 = 0x410CC200

# Thumb-заглушка: ldr r3,[r0]; str r3,[r1]; adds r0,#4; adds r1,#4;
#                subs r2,#1; bne -7; bkpt 0
STUB = bytes.fromhex("03680b6004300431013af9d100be")

EXPECTED_DEFAULT = 0x337F     # стоковая DEXP Mace (CS1)


# --------------------------------------------------------------------------
# Утилиты
# --------------------------------------------------------------------------

def sonix_checksum(data: bytes) -> int:
    """Сумма 16-битных LE-слов, младшие 16 бит."""
    total = 0
    n = len(data) & ~1
    for i in range(0, n, 2):
        total += data[i] | (data[i + 1] << 8)
    return total & 0xFFFF


def plausible(data: bytes) -> bool:
    """Похоже ли это на настоящий образ прошивки."""
    if len(data) < 0x100:
        return False
    if data == b"\x00" * len(data) or data == b"\xff" * len(data):
        return False
    sp = int.from_bytes(data[0:4], "little")
    pc = int.from_bytes(data[4:8], "little")
    if not (0x20000000 <= sp <= 0x20002000):
        return False
    if not (pc & 1) or (pc & ~1) >= FLASH_SIZE:
        return False
    # слишком много 0xFF/0x00 подряд — явно не образ
    zero = data.count(0x00)
    ff = data.count(0xFF)
    if zero > len(data) * 0.9 or ff > len(data) * 0.9:
        return False
    return True


def wait_halted(target, timeout: float = 2.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            if target.is_halted():
                return True
        except Exception:
            pass
        time.sleep(0.005)
    return False


def read_block(target, addr: int, size: int) -> bytes:
    return bytes(target.read_memory_block8(addr, size))


# --------------------------------------------------------------------------
# Способы дампа
# --------------------------------------------------------------------------

def dump_direct(target, size: int) -> bytes:
    return read_block(target, FLASH_BASE, size)


def dump_stub(target, size: int, chunk: int = 0x400) -> bytes:
    """Копирование флеша в SRAM через Thumb-заглушку."""
    target.write_memory_block8(STUB_ADDR, STUB)
    target.write_core_register("primask", 1)   # запретить прерывания

    out = bytearray()
    for off in range(0, size, chunk):
        n = min(chunk, size - off)
        target.write_core_register("r0", FLASH_BASE + off)
        target.write_core_register("r1", BUF_ADDR)
        target.write_core_register("r2", n // 4)
        target.write_core_register("pc", STUB_ADDR)
        target.resume()
        if not wait_halted(target, timeout=2.0):
            # заглушка не дошла до bkpt — вероятно, исполнение из SRAM запрещено
            try:
                target.halt()
                pc = target.read_core_register("pc")
                raise RuntimeError(
                    f"заглушка не остановилась на offset 0x{off:04x}; "
                    f"PC=0x{pc:08x} (исполнение из SRAM, похоже, запрещено)"
                )
            except RuntimeError:
                raise
            except Exception:
                raise RuntimeError(
                    f"заглушка не остановилась на offset 0x{off:04x}"
                )
        out += read_block(target, BUF_ADDR, n)
    return bytes(out)


def find_gadget(rom: bytes, base: int):
    """Ищет `ldr r0,[r1] ; bx lr` (08 68 70 47) в boot ROM."""
    for i in range(0, len(rom) - 4, 2):
        if rom[i:i + 2] == b"\x08\x68" and rom[i + 2:i + 4] == b"\x70\x47":
            return base + i
    return None


def dump_gadget(target, size: int) -> bytes:
    """Чтение по одному слову через ROM-гаджет. Медленно, но надёжно."""
    rom = read_block(target, BOOT_ROM_BASE, BOOT_ROM_SIZE)
    gadget = find_gadget(rom, BOOT_ROM_BASE)
    if gadget is None:
        raise RuntimeError(
            "в boot ROM не найден гаджет ldr r0,[r1]; bx lr "
            "(возможно, boot ROM тоже закрыт по SWD)"
        )
    print(f"[gadget] найден по адресу 0x{gadget:08x}; чтение по 4 байта...")
    out = bytearray()
    total = size // 4
    for i, addr in enumerate(range(FLASH_BASE, FLASH_BASE + size, 4)):
        target.write_core_register("r1", addr)
        target.write_core_register("pc", gadget)
        target.step()
        val = target.read_core_register("r0") & 0xFFFFFFFF
        out += val.to_bytes(4, "little")
        if i % 2048 == 0 and i:
            print(f"[gadget] {i}/{total} слов")
    return bytes(out)


# --------------------------------------------------------------------------
# Подключение
# --------------------------------------------------------------------------

def open_session(freq_khz: int):
    try:
        from pyocd.core.helpers import ConnectHelper
    except ImportError:
        sys.exit(
            "pyOCD не установлен. Установите:\n"
            "  pipx install pyocd\n"
            "или:\n"
            "  pip install --user pyocd"
        )

    kwargs = dict(target_override="cortex_m", options={"frequency": freq_khz})
    try:
        session = ConnectHelper.session_with_chosen_probe(return_first=True, **kwargs)
    except TypeError:
        session = ConnectHelper.session_with_chosen_probe(**kwargs)
    session.open()
    return session


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Дампер прошивки SN32F24xB (HFD2201KBA) по SWD"
    )
    ap.add_argument("-o", "--output", default="oem_dump.bin",
                    help="куда сохранить образ (по умолчанию oem_dump.bin)")
    ap.add_argument("--expect", type=lambda s: int(s, 0), default=EXPECTED_DEFAULT,
                    help="ожидаемая контрольная сумма Sonix (по умолчанию 0x337f)")
    ap.add_argument("--method", choices=["auto", "direct", "stub", "gadget"],
                    default="auto", help="способ чтения (по умолчанию auto)")
    ap.add_argument("--freq", type=int, default=1000,
                    help="частота SWD в кГц (по умолчанию 1000)")
    ap.add_argument("--size", type=lambda s: int(s, 0), default=FLASH_SIZE,
                    help="размер образа в байтах (по умолчанию 0x10000)")
    ap.add_argument("--chunk", type=lambda s: int(s, 0), default=0x400,
                    help="размер блока для stub (по умолчанию 0x400)")
    ap.add_argument("--no-verify", action="store_true",
                    help="не сверять контрольную сумму")
    ap.add_argument("--reset", action="store_true",
                    help="сбросить плату после дампа")
    ap.add_argument("--dry-run", action="store_true",
                    help="только проверить связь и CPUID, ничего не читать")
    args = ap.parse_args()

    session = None
    try:
        print(f"[swd] подключение, частота {args.freq} кГц...")
        session = open_session(args.freq)
        target = session.target
        target.halt()

        cpuid = int.from_bytes(read_block(target, CPUID_ADDR, 4), "little")
        print(f"[swd] CPUID = 0x{cpuid:08x}"
              + ("  (Cortex-M0)" if cpuid == CPUID_M0 else ""))

        if args.dry_run:
            print("[swd] dry-run: связь есть, чтение не выполняется")
            return 0

        method = args.method
        data = None
        used = None

        if method in ("auto", "direct"):
            try:
                data = dump_direct(target, args.size)
                if plausible(data):
                    used = "direct"
                    print("[dump] прямое чтение сработало (CS0)")
                elif method == "direct":
                    print("[dump] прямое чтение вернуло мусор "
                          "(CS1 или закрытый флеш)")
                    data = None
            except Exception as e:
                print(f"[dump] прямое чтение не удалось: {e}")
                data = None

        if data is None and method in ("auto", "stub"):
            try:
                print("[dump] пробую SRAM-заглушку...")
                data = dump_stub(target, args.size, args.chunk)
                if plausible(data):
                    used = "stub"
                    print("[dump] SRAM-заглушка сработала")
                else:
                    print("[dump] заглушка вернула неправдоподобный образ")
                    data = None
            except Exception as e:
                print(f"[dump] заглушка не удалась: {e}")
                data = None

        if data is None and method in ("auto", "gadget"):
            print("[dump] пробую ROM-гаджет...")
            data = dump_gadget(target, args.size)
            used = "gadget"

        if data is None:
            print("[dump] не удалось прочитать флеш ни одним способом", file=sys.stderr)
            return 2

        checksum = sonix_checksum(data)
        sha = hashlib.sha256(data).hexdigest()

        out_path = Path(args.output)
        out_path.write_bytes(data)

        info = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "file": str(out_path),
            "size": len(data),
            "method": used,
            "cpuid": f"0x{cpuid:08x}",
            "sonix_checksum": f"0x{checksum:04x}",
            "expected_checksum": f"0x{args.expect:04x}",
            "checksum_match": checksum == args.expect,
            "sha256": sha,
            "plausible": plausible(data),
        }
        info_path = out_path.with_suffix(out_path.suffix + ".json")
        info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")

        print()
        print(f"[ok] образ:     {out_path} ({len(data)} байт)")
        print(f"[ok] способ:    {used}")
        print(f"[ok] checksum:  0x{checksum:04x} "
              f"(ожидалось 0x{args.expect:04x})")
        print(f"[ok] sha256:    {sha}")
        print(f"[ok] info:      {info_path}")

        if not args.no_verify and checksum != args.expect:
            print()
            print("ВНИМАНИЕ: контрольная сумма не совпала с ожидаемой.",
                  file=sys.stderr)
            print("Это может быть другая ревизия прошивки или сбой чтения.",
                  file=sys.stderr)
            return 3

        if not plausible(data):
            print("ВНИМАНИЕ: образ не похож на прошивку (вектор сброса/SP).",
                  file=sys.stderr)
            return 4

        return 0

    except KeyboardInterrupt:
        print("\n[swd] прервано пользователем", file=sys.stderr)
        return 130
    finally:
        if session is not None:
            try:
                if args.reset:
                    session.target.reset()
                session.close()
            except Exception:
                pass


if __name__ == "__main__":
    sys.exit(main())
