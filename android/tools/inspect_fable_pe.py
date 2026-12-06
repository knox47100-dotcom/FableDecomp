#!/usr/bin/env python3
"""Inspect a user-supplied Fable PC PE executable without modifying it.

No third-party packages are required. The executable is read locally; this
script never uploads or copies proprietary game files.
"""
from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from pathlib import Path


class PEError(Exception):
    pass


def u16(data: bytes, off: int) -> int:
    if off < 0 or off + 2 > len(data):
        raise PEError("Unexpected end of file while reading 16-bit field")
    return struct.unpack_from("<H", data, off)[0]


def u32(data: bytes, off: int) -> int:
    if off < 0 or off + 4 > len(data):
        raise PEError("Unexpected end of file while reading 32-bit field")
    return struct.unpack_from("<I", data, off)[0]


def c_string(data: bytes, off: int, limit: int = 512) -> str:
    if off < 0 or off >= len(data):
        return "<invalid string RVA>"
    end = data.find(b"\0", off, min(len(data), off + limit))
    if end < 0:
        end = min(len(data), off + limit)
    return data[off:end].decode("ascii", errors="replace")


def inspect(path: Path) -> str:
    data = path.read_bytes()
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise PEError("Not a valid DOS/PE executable (missing MZ header)")

    pe_off = u32(data, 0x3C)
    if pe_off + 24 > len(data) or data[pe_off:pe_off + 4] != b"PE\0\0":
        raise PEError("PE signature not found")

    coff = pe_off + 4
    machine = u16(data, coff)
    section_count = u16(data, coff + 2)
    optional_size = u16(data, coff + 16)
    optional = coff + 20
    magic = u16(data, optional)

    machine_names = {0x014C: "x86", 0x8664: "x86-64", 0x01C0: "ARM",
                     0x01C4: "ARMv7", 0xAA64: "ARM64"}
    machine_name = machine_names.get(machine, f"unknown (0x{machine:04X})")
    if magic == 0x10B:
        pe_kind, directory_base, count_off, thunk_size = "PE32", 96, 92, 4
    elif magic == 0x20B:
        pe_kind, directory_base, count_off, thunk_size = "PE32+", 112, 108, 8
    else:
        raise PEError(f"Unsupported optional-header magic 0x{magic:04X}")

    image_base = u32(data, optional + 28) if magic == 0x10B else struct.unpack_from("<Q", data, optional + 24)[0]
    entry_rva = u32(data, optional + 16)
    size_image = u32(data, optional + 56)
    subsystem = u16(data, optional + 68)

    section_table = optional + optional_size
    sections = []
    for i in range(section_count):
        off = section_table + i * 40
        if off + 40 > len(data):
            raise PEError("Section table extends beyond end of file")
        name = data[off:off + 8].split(b"\0", 1)[0].decode("ascii", "replace")
        virtual_size, virtual_address, raw_size, raw_ptr = struct.unpack_from("<IIII", data, off + 8)
        sections.append((name, virtual_address, max(virtual_size, raw_size), raw_ptr, raw_size))

    def rva_to_offset(rva: int) -> int:
        if rva < u32(data, optional + 60):
            return rva
        for _, va, span, raw_ptr, raw_size in sections:
            if va <= rva < va + span:
                delta = rva - va
                if delta >= raw_size:
                    raise PEError(f"RVA 0x{rva:X} points into an unbacked section area")
                return raw_ptr + delta
        raise PEError(f"Cannot map RVA 0x{rva:X} to file offset")

    imports = []
    dir_count = u32(data, optional + count_off)
    if dir_count > 1 and optional_size >= directory_base + 16:
        import_rva = u32(data, optional + directory_base + 8)
        import_size = u32(data, optional + directory_base + 12)
        if import_rva and import_size:
            imp_off = rva_to_offset(import_rva)
            max_desc = min(import_size // 20 + 1, 4096)
            for i in range(max_desc):
                desc = imp_off + i * 20
                if desc + 20 > len(data):
                    break
                oft, timestamp, chain, name_rva, first_thunk = struct.unpack_from("<IIIII", data, desc)
                if not any((oft, timestamp, chain, name_rva, first_thunk)):
                    break
                dll = c_string(data, rva_to_offset(name_rva))
                imports.append(dll)

    sha256 = hashlib.sha256(data).hexdigest()
    md5 = hashlib.md5(data).hexdigest()
    lines = [
        f"File: {path.name}",
        f"Size: {len(data):,} bytes",
        f"SHA-256: {sha256}",
        f"MD5: {md5}",
        f"Format: {pe_kind}",
        f"Machine: {machine_name}",
        f"Image base: 0x{image_base:X}",
        f"Entry point RVA: 0x{entry_rva:X}",
        f"Image size: {size_image:,} bytes",
        f"Subsystem: {subsystem}",
        f"Sections ({len(sections)}):",
    ]
    for name, va, span, raw, raw_size in sections:
        lines.append(f"  {name:8} RVA=0x{va:08X} span=0x{span:X} raw=0x{raw:08X} raw_size=0x{raw_size:X}")
    lines.append(f"Imported DLLs ({len(imports)}):")
    lines.extend(f"  {name}" for name in imports)
    if not imports:
        lines.append("  <none found in the PE import directory>")
    if machine == 0x014C and magic == 0x10B:
        lines.append("Compatibility: expected 32-bit x86 Windows executable.")
    else:
        lines.append("WARNING: this is not the expected PE32 x86 target; verify the game edition.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path, help="Path to the user's Fable.exe")
    parser.add_argument("--output", type=Path, help="Optional path for the text report")
    args = parser.parse_args()
    try:
        report = inspect(args.exe)
    except (OSError, PEError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(report)
    if args.output:
        args.output.write_text(report + "\n", encoding="utf-8")
        print(f"Report saved to: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
