#!/usr/bin/env python3
"""Small, fail-closed x86-32 instruction lifter proof of concept.

This is deliberately NOT a whole-executable translator. It supports a tiny,
documented subset so semantics can be tested before expanding instruction
coverage. Unknown encodings are rejected with their guest address.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from pathlib import Path

REGS = ("eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi")


class LiftError(ValueError):
    pass


@dataclass(frozen=True)
class Insn:
    address: int
    size: int
    code: str
    terminal: bool = False


def _need(code: bytes, i: int, n: int, pc: int) -> None:
    if i + n > len(code):
        raise LiftError(f"truncated instruction at 0x{pc:08X}")


def decode_one(code: bytes, i: int, base: int) -> Insn:
    pc = base + i
    _need(code, i, 1, pc)
    op = code[i]
    # Register push/pop and immediate register loads.
    if 0x50 <= op <= 0x57:
        return Insn(pc, 1, f"push32(s, s->{REGS[op - 0x50]});")
    if 0x58 <= op <= 0x5F:
        return Insn(pc, 1, f"s->{REGS[op - 0x58]} = pop32(s);")
    if 0xB8 <= op <= 0xBF:
        _need(code, i, 5, pc)
        imm = int.from_bytes(code[i + 1:i + 5], "little")
        return Insn(pc, 5, f"s->{REGS[op - 0xB8]} = UINT32_C(0x{imm:08X});")
    if op == 0x90:
        return Insn(pc, 1, "/* nop */")
    if op == 0xC3:
        return Insn(pc, 1, "return;", True)
    if op == 0xC9:
        return Insn(pc, 1, "s->esp = s->ebp; s->ebp = pop32(s);")
    if op in (0x68, 0x6A):
        n = 4 if op == 0x68 else 1
        _need(code, i, 1 + n, pc)
        raw = int.from_bytes(code[i + 1:i + 1 + n], "little", signed=(n == 1))
        return Insn(pc, 1 + n, f"push32(s, UINT32_C(0x{raw & 0xFFFFFFFF:08X}));")
    if op in (0xE8, 0xE9):
        _need(code, i, 5, pc)
        disp = int.from_bytes(code[i + 1:i + 5], "little", signed=True)
        target = (pc + 5 + disp) & 0xFFFFFFFF
        if op == 0xE8:
            return Insn(pc, 5, f"push32(s, UINT32_C(0x{pc + 5:08X})); s->eip = UINT32_C(0x{target:08X}); return;")
        return Insn(pc, 5, f"s->eip = UINT32_C(0x{target:08X}); return;")
    if op == 0x0F:
        _need(code, i, 2, pc)
        op2 = code[i + 1]
        if 0x80 <= op2 <= 0x8F:
            _need(code, i, 6, pc)
            disp = int.from_bytes(code[i + 2:i + 6], "little", signed=True)
            target = (pc + 6 + disp) & 0xFFFFFFFF
            cond = op2 & 0xF
            # Conditional branches are emitted as explicit flag tests.
            tests = ("s->of", "!s->of", "s->cf", "!s->cf", "s->zf",
                     "!s->zf", "s->cf || s->zf", "!s->cf && !s->zf",
                     "s->sf", "!s->sf", "s->pf", "!s->pf",
                     "s->sf != s->of", "s->sf == s->of",
                     "s->zf || (s->sf != s->of)", "!s->zf && (s->sf == s->of)")
            return Insn(pc, 6, f"if ({tests[cond]}) {{ s->eip = UINT32_C(0x{target:08X}); return; }}")
    raise LiftError(f"unsupported opcode 0x{op:02X} at guest address 0x{pc:08X}")


def lift(code: bytes, base: int) -> str:
    if not code:
        raise LiftError("empty input")
    out = []
    i = 0
    while i < len(code):
        insn = decode_one(code, i, base)
        out.append(f"    /* 0x{insn.address:08X}: {code[i:i+insn.size].hex(' ')} */")
        out.append(f"    {insn.code}")
        i += insn.size
        if insn.terminal and i != len(code):
            raise LiftError(f"bytes after terminal instruction at 0x{insn.address:08X}")
    return "\n".join(out)


HEADER = r'''#include <stdint.h>
typedef struct {
    uint32_t eax, ecx, edx, ebx, esp, ebp, esi, edi, eip;
    uint8_t cf, pf, af, zf, sf, of;
    uint8_t *guest_memory;
    uint32_t guest_memory_size;
} FableGuest32;
static uint32_t guest_read32(FableGuest32 *s, uint32_t a) {
    if (a > s->guest_memory_size || s->guest_memory_size - a < 4) return 0;
    return (uint32_t)s->guest_memory[a] |
      ((uint32_t)s->guest_memory[a+1] << 8) |
      ((uint32_t)s->guest_memory[a+2] << 16) |
      ((uint32_t)s->guest_memory[a+3] << 24);
}
static void guest_write32(FableGuest32 *s, uint32_t a, uint32_t v) {
    if (a > s->guest_memory_size || s->guest_memory_size - a < 4) return;
    s->guest_memory[a]=(uint8_t)v; s->guest_memory[a+1]=(uint8_t)(v>>8);
    s->guest_memory[a+2]=(uint8_t)(v>>16); s->guest_memory[a+3]=(uint8_t)(v>>24);
}
static void push32(FableGuest32 *s, uint32_t v) { s->esp -= 4; guest_write32(s,s->esp,v); }
static uint32_t pop32(FableGuest32 *s) { uint32_t v=guest_read32(s,s->esp); s->esp += 4; return v; }
'''


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path, help="raw x86 instruction bytes")
    ap.add_argument("--base", type=lambda x: int(x, 0), default=0x1000)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    try:
        body = lift(args.input.read_bytes(), args.base)
    except (OSError, LiftError) as e:
        ap.error(str(e))
    result = HEADER + "\nvoid fable_lifted_slice(FableGuest32 *s) {\n" + body + "\n}\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
