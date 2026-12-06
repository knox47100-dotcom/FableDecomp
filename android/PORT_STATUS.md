# Android ARM64 port track

## Status

Research/prototype branch: `android-arm64-prototype`.

This is a porting workstream, not a playable Android build. The published
reconstruction still does not contain a complete playable engine or game loop.
The existing frontend executable is a Windows integration checkpoint.

## Confirmed starting points

- The repository already has a separate modern C++23 layer under
  `rebuild/modern/`; it must remain separate from the VC7.1/x86 retail-parity
  reconstruction.
- `codec/` contains a portable LZO1X implementation.
- `bank/` contains a portable BIG bank reader/writer.
- `texture/` decodes GBANK texture data and currently links to the portable
  codec and bank libraries.
- The current platform layer is only partly portable: its mouse accumulator
  and world clock are portable, while Raw Input and XInput are Win32-specific.
- The current title viewer is Windows-only. D3D12 and Vulkan presentation in
  that tool do not constitute an Android renderer.

## First milestone: Android NDK compile proof

Before attempting game startup, create a small Android NDK/CMake target for
`arm64-v8a` that compiles the existing portable codec, bank, and texture
libraries without changing their Windows build behavior.

Acceptance criteria:

1. Configure with the Android NDK toolchain and build for `arm64-v8a`.
2. Keep Win32-only sources and tools out of the Android target.
3. Run native tests where the Android test runner permits; otherwise add a
   small Android-side smoke test that reads user-supplied game data.
4. Do not bundle retail executables, proprietary banks, artwork, videos, or
   other game assets in this repository or APK.
5. Record actual build output and device test results; do not claim success
   from a CMake configure alone.

## Later milestones (not started)

1. Add Android platform services: app lifecycle, file access, touch/gamepad
   input, audio, timing, and logging.
2. Choose and implement a renderer backend supported by the target device;
   keep rendering independent of the Windows title-viewer window code.
3. Connect asset loading and rendering to a persistent application loop.
4. Recover and connect world/gameplay initialization, simulation, entities,
   quests, saves, and audio.
5. Profile on the POCO C71 and reduce memory/graphics costs only after the
   game loop exists.

## Device target

Initial ABI target: `arm64-v8a`, subject to confirming the device's Android
ABI support. The POCO C71 is a low-end target, so performance and memory must
be measured on-device; desktop results are not evidence of mobile performance.

## Rules for this workstream

- Work only in this branch until a milestone is reviewed.
- Do not modify or replace the retail-parity sources to make an Android build
  appear to pass.
- Prefer reusing verified portable modules over rewriting them.
- Keep platform-specific code behind explicit interfaces.
- Never describe a menu, splash screen, or asset viewer as a playable port.
