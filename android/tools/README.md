# Fable Android static-recompilation tools

## M0: inspect the original PC executable locally

The inspection script reads the executable supplied by the user and writes a
plain-text report. It does not modify the executable, upload it, or include it
in this repository.

### Requirements
- Python 3.9 or newer
- The user's own legally obtained Fable: The Lost Chapters PC installation

### Run on Android with Termux

Copy only the script from this repository into Termux, then run:

```sh
python inspect_fable_pe.py "/sdcard/Download/Fable.exe" --output fable-pe-report.txt
```

The exact path depends on where the user keeps the game executable. If Android
storage is not visible in Termux, run `termux-setup-storage` once and grant
the requested storage permission.

### Expected result

The target build should identify as PE32 / x86 (machine 0x014C). The report
contains the file size, SHA-256, image base, entry-point RVA, sections, and
imported DLL names. Keep the report private if it contains information you do
not want to publish. Do not upload the proprietary executable or game DLLs to
the public repository.

This is a diagnostic milestone only. It does not translate or run the game.
