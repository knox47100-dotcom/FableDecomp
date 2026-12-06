# Android ARM64 port track — static recompilation strategy

## Decision

The primary porting strategy is now **static recompilation**, inspired by the
architecture of ttom795/Skyrim_Android. The earlier plan to begin by compiling
only the portable asset libraries is retained as a supporting milestone, not
the main route to a playable game.

This repository's existing native decompilation/reconstruction remains useful
as an evidence source for function boundaries, names, calling conventions,
class layouts, asset formats, and known engine behavior. It is not itself a
complete Android game engine.

## What the Skyrim approach actually does

A host-side analysis/lifting tool reads the user's own original x86 executable
and required x86 DLLs, discovers functions, translates machine instructions
into generated C, and compiles that generated code for arm64-v8a with the
Android NDK. A compatibility runtime supplies the operating-system and graphics
services that cannot run unchanged on Android.

We may study the public design of Skyrim_Android, but must implement and
validate a Fable-specific pipeline. Do not copy its source wholesale or assume
its fixed addresses, binary assumptions, shims, or graphics bridge apply to
Fable.

## Fable facts already established in this repository

- The target is the 32-bit x86 Windows PC executable, not the Xbox build.
- The project documents the retail executable as PE32, image base 0x400000,
  with a 14.8 MB .text section and no packer/SteamStub.
- The original executable uses the MSVC 7.1 runtime family.
- The published analysis snapshot catalogs 49,568 functions. These analysis
  records can help validate discovery, but do not mean all functions are
  already translated or runnable.
- The modern C++23 layer already contains portable BIG-bank, LZO1X, and
  GBANK texture components. These can be reused after the generated game code
  and runtime are brought up.

## Proposed architecture

1. **Input and discovery**
   - Accept only user-supplied Fable PC game files.
   - Identify exact executable/DLL versions and hashes.
   - Parse PE sections, imports, relocations, exports, and image bases.
   - Discover function boundaries and cross-check against this repository's
     analysis database where versions match.

2. **x86-to-C lifter**
   - Build a Fable-specific instruction lifter using a maintained x86
     decoder.
   - Preserve 32-bit guest address semantics, flags, integer widths,
     floating-point behavior, calling conventions, and indirect calls.
   - Generate deterministic C translation units plus a guest function table.
   - Add instruction-level and function-level differential tests against the
     original executable before trusting generated output.
   - Keep unsupported instructions and unresolved control-flow cases visible;
     never silently emit incorrect code.

3. **Guest compatibility runtime**
   - Implement guest memory/address mapping, imports, thread primitives,
     synchronization, TLS, exceptions, timers, filesystem, and required Win32
     APIs.
   - Track every unresolved import and runtime dependency.
   - Keep guest pointers and host pointers distinct on 64-bit ARM.

4. **Graphics, audio, and input**
   - Inventory the actual APIs used by this Fable PC build before choosing a
     renderer. Do not assume Skyrim's D3D9 bridge is directly reusable.
   - Create a narrow graphics compatibility layer and select a Vulkan-capable
     backend only after the API surface is measured.
   - Replace Windows input/window/audio services with Android-native services
     and SDL2 where appropriate.

5. **Android application**
   - Build an arm64-v8a APK using Gradle, CMake, and the Android NDK.
   - Load the user's legally obtained game data from app-selected storage.
   - Do not package proprietary game executables, DLLs, banks, movies, or art.

## Milestones and stop gates

### M0 — Verify inputs and feasibility
- Record executable version, hashes, PE headers, imports, sections, and DLL
  dependencies.
- Confirm the available FableDecomp analysis database corresponds to that
  exact executable.
- Produce a report only; no bulk generated code yet.

### M1 — Lifter proof
- Translate a small set of representative leaf functions.
- Compile them for arm64-v8a.
- Differential-test outputs and guest memory effects against the x86 original.
- Demonstrate branches, calls, flags, stack arguments, and floating point.

### M2 — Executable slice
- Lift a connected startup slice and its dependencies.
- Implement only the imports required by that slice.
- Prove deterministic startup progress in a host test harness.

### M3 — Android runtime shell
- Build the Android app and load the generated ARM64 code.
- Validate guest memory, threads, files, logging, and input on device.

### M4 — Rendering and game boot
- Connect the real Fable graphics path to an Android renderer.
- Load user-provided game assets and reach a genuine in-game scene.
- A logo, menu mockup, asset viewer, or authored screen does not count as
  game boot.

### M5 — Gameplay
- Connect simulation, world, entities, quests, saves, and audio.
- Profile and optimize on the POCO C71 only after a real scene runs.

## Important constraints

- Static recompilation is not a magic one-click conversion. Windows APIs,
  graphics, audio, threads, x86 memory behavior, and unsupported instructions
  still need compatibility work.
- Fable's 32-bit guest pointers cannot be treated as ordinary 64-bit host
  pointers.
- A successful NDK build is not proof that the game runs.
- Do not claim a playable port until a user-supplied retail build reaches and
  runs actual gameplay.
- Keep all work on `android-arm64-prototype` until reviewed.
- Preserve the original retail-parity sources and existing modern modules.
