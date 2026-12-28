# r2 disassembly skill — Echo Nano V1.7.0 firmware

Reverse-engineer stock firmware modules from `NANOV170.IMG` with radare2 (r2).
Purpose: trace native callers, verify hook addresses, confirm what registers hold
at patch sites before writing assembly patches. Do not rediscover this on
another machine.

## Rules

- `module33.bin` is raw Thumb code with load base `0x03080470`. Always use
  absolute addresses.
- Resolve symbols with `arm-none-eabi-nm -n playback.elf`.
- Keep stock and patched images separate, and say which one you are reading.
- Code after an unconditional branch is not proven reachable. Check xrefs first.

## Setup

Requires `arm-none-eabi-objdump`, `arm-none-eabi-nm`, `r2`, `python3`.

Stock image: `NANOV170.IMG` (gitignored, at repo root). SHA-256:
`54a45d233a23c3ce142d1da9c093cc40c46eba417aa91fe915ee867726f4a116`.

Unpack to extract module blobs:

```
python3 tools/rknano_fw.py unpack NANOV170.IMG /tmp/opencode/nanov170_unpack
```

Module blobs go to `/tmp/opencode/nanov170_unpack/modules/`. Manifest has module
exec addresses and lengths.

## Disassemble a module

Example: module 33 (exec `0x03080470`, contains the Now Playing hook at
`0x0308301e`):

```
r2 -q -a arm -b 16 -c "aa; s 0x2bae; pd 40" \
  /tmp/opencode/nanov170_unpack/modules/mod33_code_03080470.bin
```

- `-a arm -b 16`: ARM Thumb-2, 16-bit mode
- `aa`: analyze all
- `s <addr>`: seek to file offset = `exec_addr - base_exec` (e.g. `0x0308301e -
  0x03080470 = 0x2bae`)
- `pd <n>`: print disassembly of n instructions
- `afl`: list functions (r2 often finds only one function in raw blobs — expect
  flat disassembly)

List all functions: `r2 -q -a arm -b 16 -c "aa; afl" <blob>`

Find cross-references to an address: `r2 -q -a arm -b 16 -c "aa; axt <addr>" <blob>`

## What I found (module 33, verified vs guessed)

### Verified (from disassembly)

| Item | Value | Evidence |
|------|-------|----------|
| Hook address | `0x0308301e` | `playback/hooks/settings.S:1`, `out/playback/settings.patch` |
| Hook replaces | `ldrb.w r0,[r7,0x6d]` (4 bytes) at `0x0308301e` | Offset `0x2bae` in mod33 blob: `97f86d00` |
| `r7` at hook | `0x0300d164` | `ldr r7,[0x2b1c]` where `[0x2b1c]=0x300d164` at offset `0x29ec` |
| `argument` | = `r0` at hook entry | User correction; hook patch loads saved `r0` from stack at `0x03083024` and passes to `playback_begin()` |
| Patch structure | `fb playback_settings_bridge` at `0x0308301e`, then push+playback_begin code at `0x03083024` | `out/playback/settings.patch` |
| `playback_settings_bridge` | re-executes `ldrb.w r0,[r7,#0x6d]`, jumps to `0x0308319c` | `playback/bridge.S:51-62` |
| RSM words 16–126 | Unused | Only words 0–15 and 127 written/read in `playback/resume.c`, `last_book.c`, `book_preview.c`, `journal.c` |
| RSM word 127 | CRC-32 of bytes 0–507 | `playback/resume.c:84` |
| RSM dual-sector | Generation at word 1, newest valid sector wins | `playback/resume.c:49-50` |

### Guessed / not proven (static analysis limit)

| Item | Why unknown |
|------|-------------|
| `argument` value per scenario | `r0` at hook entry set by native code before `0x0308301e`. One visible path sets `r0` via `ldrh.w r0,[sl,0xf2]` at offset `0x2ba0` then `cmp r0,#0x63` (`beq` to hook). `sl` provenance not fully traced. Cannot prove all incoming paths without dynamic tracing. |
| `argument` for boot Now Playing vs browser music vs browser book vs next/prev vs auto-advance | Same limitation — need dynamic trace or logging build |

## Safe test approach

If static analysis can't settle `argument` values, build a temporary logging-only
image on branch `phase-1-diagnostic-logging`:

1. Add a temporary patch in `playback/hooks/settings.S` that calls `dbg_printf`
   (at `0x03071e28`, in `patches/fw.inc`) with `argument`, `half(STATE+0xf2)`,
   `playback_active`
2. `dbg_printf` output accumulates in a RAM log buffer and is written to
   `CFWLOG.TXT` in the storage root on refresh/shutdown (`src/cfw.c:122-132`)
3. User reads `CFWLOG.TXT` via USB after running scenarios
4. Confirm `dbg_printf` is safe from hook context (native function, preserves
   registers per ARM APCS — verify before use)

Build date: user provides a date newer than the image on their player. Recovery
image gets a later date. Never flash — user flashes.

## Commands cheat sheet

```
# Unpack image
python3 tools/rknano_fw.py unpack NANOV170.IMG /tmp/opencode/nanov170_unpack

# Disassemble at hook address (module 33)
r2 -q -a arm -b 16 -c "aa; s 0x2bae; pd 40" mod33_code_03080470.bin

# List functions in a module blob
r2 -q -a arm -b 16 -c "aa; afl" mod33_code_03080470.bin

# Cross-references to an address
r2 -q -a arm -b 16 -c "aa; axt 0x2bae" mod33_code_03080470.bin

# objdump alternative
arm-none-eabi-objdump -D -b binary -m arm --adjust-vma 0x03080470 mod33_code_03080470.bin