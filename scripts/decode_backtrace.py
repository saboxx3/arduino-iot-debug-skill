#!/usr/bin/env python3
"""
Decode ESP32 / ESP8266 Backtrace addresses using PlatformIO's installed addr2line
and the project's .pio/build/<env>/firmware.elf file.
"""

import argparse
import glob
import os
import re
import subprocess
import sys
from pathlib import Path

ADDR_RE = re.compile(r"(0x4[0-9a-fA-F]{7})(?::0x[0-9a-fA-F]{8})?")


def find_elf(env: str | None) -> Path | None:
    pio_build = Path.cwd() / ".pio" / "build"
    if not pio_build.is_dir():
        return None
    if env:
        candidate = pio_build / env / "firmware.elf"
        return candidate if candidate.is_file() else None
    elfs = sorted(pio_build.glob("*/firmware.elf"), key=lambda p: p.stat().st_mtime, reverse=True)
    return elfs[0] if elfs else None


def find_addr2line(elf_path: Path) -> str | None:
    packages_dir = Path.home() / ".platformio" / "packages"
    if not packages_dir.is_dir():
        return None
    env_name = elf_path.parent.name.lower()
    patterns = [
        "toolchain-xtensa-esp*/bin/*addr2line*.exe",
        "toolchain-riscv32-esp*/bin/*addr2line*.exe",
        "toolchain-xtensa*/bin/*addr2line*.exe",
        "toolchain-*/bin/*addr2line*.exe",
    ]
    candidates = []
    for pat in patterns:
        candidates.extend(glob.glob(str(packages_dir / pat)))

    # Prefer matching architecture based on env name
    if any(k in env_name for k in ("c3", "c6", "h2", "p4")):
        for c in candidates:
            if "riscv" in c.lower():
                return c
    if "s3" in env_name:
        for c in candidates:
            if "esp32s3" in c.lower():
                return c
    if "s2" in env_name:
        for c in candidates:
            if "esp32s2" in c.lower():
                return c
    return candidates[0] if candidates else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Decode ESP32/ESP8266 backtrace addresses.")
    parser.add_argument("--backtrace", help="Backtrace line or hex addresses")
    parser.add_argument("--log", help="Log file containing Backtrace: 0x...")
    parser.add_argument("--elf", help="Explicit path to firmware.elf")
    parser.add_argument("--env", help="PlatformIO environment name")
    args = parser.parse_args()

    text = ""
    if args.backtrace:
        text += args.backtrace + "\n"
    if args.log:
        text += Path(args.log).read_text(encoding="utf-8", errors="ignore")
    if not text.strip():
        print("ERROR: Provide --backtrace or --log", file=sys.stderr)
        return 2

    addrs = ADDR_RE.findall(text)
    if not addrs:
        print("No ESP code addresses (0x4xxxxxxx) found in input.")
        return 0

    elf = Path(args.elf) if args.elf else find_elf(args.env)
    if not elf or not elf.is_file():
        print("ERROR: firmware.elf not found. Build the project first with 'pio run'.", file=sys.stderr)
        return 2

    addr2line = find_addr2line(elf)
    if not addr2line:
        print("ERROR: Could not locate PlatformIO addr2line toolchain under ~/.platformio/packages.", file=sys.stderr)
        return 2

    print(f"[DECODE] ELF: {elf}")
    print(f"[DECODE] Tool: {addr2line}")
    print(f"[DECODE] Addresses: {' '.join(addrs)}")
    print("-" * 60)
    cmd = [addr2line, "-pfiaC", "-e", str(elf), *addrs]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.stdout:
        print(res.stdout.strip())
    if res.stderr:
        print(res.stderr.strip(), file=sys.stderr)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
