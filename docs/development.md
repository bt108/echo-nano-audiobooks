# Development guide

Technical reference for Echo Nano Audiobooks, a fork of
pkronstrom/echo-nano-audiobooks based on NaniteCFW 6.0.5 (upstream commit
ea4e6dc) and stock Echo Nano V1.7.0 firmware.

Related documents:

- [README.md](../README.md): overview, features and build commands.
- [User guide](user-guide.md): card setup and player controls.
- [Recovery and device history](recovery.md): safety rules and incidents.
- [r2 disassembly skill](../skills/r2-disassembly.md): stock module workflow
  and verified findings for module 33.

## Build and checks

Required: stock V1.7.0 NANOV170.IMG at the repo root (gitignored, SHA-256
54a45d233a23c3ce142d1da9c093cc40c46eba417aa91fe915ee867726f4a116), GNU make
4.3+, Python 3.10+, and Arm GNU Toolchain 14.2.1. Optional for make test:
FFmpeg and unicorn 2.1.4 in .venv.

```sh
make check
make audiobook AUDIOBOOK_DATE=YYYYMMDD
make test AUDIOBOOK_DATE=YYYYMMDD
.venv/bin/python tools/run_tests.py
.venv/bin/python -m unittest discover -s tests -v
```

`make audiobook` writes out/audiobook/NANOV170.IMG and a stock recovery image
dated one day later. The build rejects other stock versions and enforces the
memory layout. Date must be newer than the firmware on the player; recovery
image must be newer than the custom image. With the current source,
AUDIOBOOK_DATE=20261124 produces custom SHA-256
05ae7071d578f6bccf91fbf134225ad9e8336bc45d6f1da205e59adafc22563b and
recovery SHA-256
d4ce14490aa4e8605e21b5a9f9a423e887ce5ae0494948da076299db65e76e10.
No releases or CI workflows are maintained.

`make test` rebuilds images and runs the host/ARM checks. `tools/run_tests.py`
runs one process per test module across CPU cores; the direct unittest command
runs them serially. Passing tests or emulation do not prove hardware boot
safety. Most tests parse or emulate built payloads; storage and host tool tests
use Python unittest.

## Repository layout

- `patches/`: byte/string patches and small Thumb-2 assembly patches against
  stock V1.7.0 modules.
- `src/`: refresh-time C blob for faster tag reading, Recent Albums, Artists,
  Shuffle scope and CFWLOG.
- `playback/`: resident audiobook code and hooks. Built by
  `tools/build_playback.sh`; linked at 0x03092400 with loader at 0x03072e28.
- `browser_sort/`: native File Browser overlay (natural folder sorting, sorted
  folder playback and, until the next cleanup step, automatic book preparation).
- `experiments/audiobook_speed/`: host-tested speed core; its core is included
  by playback/speed_core.c, while host-only packet helpers are excluded by
  SPEED_FIRMWARE_MINIMAL.
- `experiments/auto_book_prepare/` and `experiments/native_file_creation/`:
  automatic preparation code linked into browser_sort; known not to work on
  device and scheduled for removal in PLAN.md.
- `tools/`: build/patch/image helpers, `run_tests.py` (parallel test runner),
  `prepare_book.py` (host book preparation) and `icons.py` with
  `assets/icons.json` (frozen menu bitmaps). `tools/playback_layout.py`
  validates hook sites, memory bounds, browser backing and icon targets on
  every audiobook build.
- `tests/`: host and ARM/Unicorn regression tests.
- `skills/`: agent workflow notes; start with `skills/r2-disassembly.md`.

## Memory layout and loader

| Region | Bounds | Purpose |
|---|---|---|
| Playback RAM | 0x03092400..0x0309fff0 | Resident code and persistent state |
| Reboot flag | 0x0309fff0..0x030a0000 | Preserved, never allocated |
| Playback flash staging | 0x36200..0x3d000 | 26,112 B sector-rounded payload |
| Browser backing | 0x3d000..0x42b48 | Checked-zero refresh sort-buffer tail |

Only module 40 (media-library refresh) overlaps playback RAM, and lifetimes are
mutually exclusive: refreshing invalidates the playback header so the loader
reloads the current payload and clears BSS on next entry. The stock byte-reader
bulk path reads the tail of a partial sector from the wrong place; the payload
size is therefore sector-rounded and padding/BSS bounds are checked. The
startup stub at 0x030660ca invalidates the header before callbacks to avoid
accepting retained old payload RAM. The loader reuses the 84-byte out-of-bounds
debug string and calls the payload entry.

Baseline payload (before the planned auto-prep removal): playback 27,880 text
+ 27,952 BSS = 55,832 B, leaving 472 B below 0x0309fff0; browser 14,012 text +
5,320 BSS, ending at 0x030803f8, 120 B below the decoder boundary 0x03080470.
This is static allocation headroom, not a stack bound. Do not raise the upper
limit to fit new code; free static space first. Unused global-key files and
host-only speed packet helpers were already removed from the firmware.

## Image format

| Offset | Content |
|---|---|
| `0x000` | u16 year, u16 monthday (BCD build date); loader boots newest valid slot |
| `0x010` | `"Rockchip"`, `0x030` `"RKnano SDK 1.0"` |
| `0x070..0x150` | resource section table (offset/length pairs) |
| `0x1F4` | firmware length, `0x1F8` `"RKnanoFW"` |
| `0x200` | module table: `load_base`, `count`, then 8-word entries |
| `0xF8C` | module 0 (resident kernel) at `0x03050000`; overlays follow |
| `0x15212C` | sysdefault, fonts, codepage, lang (21 languages), images |
| `fw_len` | copy of the `0x200` header, compared with sector 0 by the loader |
| `end-4` | Rockchip CRC32 (poly `0x04C10DB7`, MSB-first, init 0) |

## Storage formats

BOOK.M3U is UTF-8 text; lines relative to the playlist folder; # comments;
limits 256 tracks, 512 non-comment lines, 1 MiB, 1024 bytes/line and 255-char
resolved paths. Natural sorting uses numeric-aware filename comparison; folder
playback copies up to 256 sorted audio identities into the RAM queue. Cold
start does not rebuild sorted folder order; reselect a track.

BOOK.RSM is 1024 bytes (two 512-byte alternating sectors), magic ENR1
0x31524e45, generation, playlist signature, position (1-based chapter), ms,
chapter identity, speed, durable Continue tag/selection and playlist identity,
CRC-32 at word 127 over bytes 0-507. Speed is word 8: 0x53504400 + quarters
(4..8); invalid values fall back to 1x. Autosave runs about every 30,000 ticks
(TICKS 0x0300d144 at 100 Hz = 5 min) and on stop.

BOOK.BMK is 1024 bytes with two alternating sectors, magic ENB1 0x31424e45,
generation, playlist fingerprint, count 0..60, entries of chapter+ms, CRC-32
at bytes 508..511. Missing companions fail closed; prepare_book.py creates
them. Resume saves never modify BMK and bookmark writes never modify RSM.

## Key hooks and current findings

Message format: key = msg & 0x0fffffff, phase = msg >> 28. playback_active is
0 for music, 1 for books, 2 for sorted folders. Books consume directional
Prev/Next phases 1-5 and seek on phases 2-4 (key 4 +10s, key 8 -10s); phase 6
keeps the native double-Previous bookmark route. Music and sorted folders keep
native track changes.

Screen-off key conversion happens in module 0 decoder 0x03063242: branch
0x03063b88 checks screen-off flag 0x0300d7d4 and converts directional events
to MusicService commands, returning 0 at 0x03063c48. A 4-byte hook at
0x03063b88 enters resident playback_screenoff_key_hook. Consumed messages exit
through 0x03063c3c; all others must re-execute both overwritten instructions
(`ldr r1,[pc,#196]` = 0x40000004 and `subs r0,r4,r1`) and resume at 0x03063b8c.
Omitting the subs breaks screen-off play/pause (fixed in 20261205, after the
rejected 20261203). Screen-on locked seek uses hook 0x0307bc7e.

Other important sites: settings/playback_begin hook 0x0308301e -> 0x03083024;
favorite/bookmark gesture guard at 0x03052d68 (native queries 0x030638ac and
0x030638ee); bookmark service poll 0x03082d4c / 0x03083084; refresh/library
hooks and navigation menu remapping are in tools/playback_layout.py HOOKS.
Bookmark gesture requests are captured in the UI handler and written by the
player poll; a missing/failed journal write reports Bookmark failed.

## Diagnostics and open bugs

Temporary DIAG.TXT logging (20261125, DIAG_LOG in playback/session.c) wrote
`argument meta` at playback_begin. meta low 16 bits = half(STATE+0xf2), bits
16-17 playback_active, bits 18-19 pending, bit 20 path_armed. Device results
(all argument 0x03005c28):

| Scenario | meta |
|---|---|
| Book, reboot, open Now Playing directly | 00000063 (f2=0x63, active 0, pending 0) |
| Music, reboot, open Now Playing | 00000001 |
| Book then music, reboot, Now Playing | 00000001 |
| Book auto-advance | 00050063 (f2=0x63, active 1, pending 1) |
| Reboot, song/browser or book/browser | 00060063 (f2=0x63, active 2, pending 1) |

Known bugs (see PLAN.md for next actions):
- Now Playing after reboot opens the last book as plain music (active 0, no
  book context). Audiobooks -> Continue works through last_book_restore and
  book_load.
- End-of-book freeze reported on 20261125 at the end of Bhagavad Lila Part 3;
  only volume and power work after. Root cause unknown; diagnostic build
  context not ruled out.
- Bookmark gesture (Volume Down double-press reports failure) while saving via
  the Bookmarks menu works. Check missing/corrupt BOOK.BMK and the gesture
  feedback path before assuming the hook is broken.
- Automatic preparation never worked on device; it is still linked into
  browser_sort pending removal. Use tools/prepare_book.py.

Volume is entirely native; no resident volume register/setter has been found
yet. Known unrelated state: pause state u16 at 0x0300d81a (0 playing, 3
paused), STATE block 0x0300d85c, TICKS 0x0300d144; native pause 0x030816ee,
resume 0x03081f10. This blocks the sleep-timer fade. Power-saving patches are
excluded by default (POWER_SAVE=0) and are optional last.
