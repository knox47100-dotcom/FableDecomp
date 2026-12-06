# x86-to-C lifter proof of concept

`android/tools/x86_lifter.py` is the first executable piece of the static-recompilation pipeline.

It accepts a raw byte sequence and emits a C function operating on an explicit
32-bit guest CPU state. The initial instruction subset is intentionally small:
NOP, RET, LEAVE, register PUSH/POP, MOV reg,imm32, PUSH imm8/imm32, CALL/JMP
relative, and near conditional branches.

## Why this is small

This is a semantic proof, not a Fable.exe translator. It does not yet decode
ModRM/SIB, memory operands, arithmetic flags, floating point, x87/SSE, indirect
calls, relocations, exception metadata, or imported Win32 calls. Unknown
opcodes are rejected rather than guessed. The guest stack and memory helpers
are bounds checked; production runtime must report faults rather than silently
returning zero.

## Run in CI

The repository workflow runs its unit tests with the system Python. No game
files are needed for these tests. The original executable and DLLs must remain
private and are not workflow inputs.

## Next engineering gates

1. Add a maintained decoder backend (Capstone/Zydis) for instruction
   boundaries, while keeping Fable-specific semantic lowering under tests.
2. Implement ModRM/SIB and arithmetic/flag semantics.
3. Add a differential harness using small, legally obtained test fixtures.
4. Match the exact Fable build's executable and function database before
   attempting function discovery or bulk lifting.
5. Add ARM64 NDK compilation only after generated C passes host-side semantic
   tests. A successful compile alone is not correctness.
