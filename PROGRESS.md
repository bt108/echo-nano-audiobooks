# PROGRESS

## 2026-12-28 — disassembly rules placement

- Question being answered: Where should the four r2/disassembly rules live?
- Command run and what it showed: `git diff --stat` after reverting the
  provisional `AGENTS.md` addition showed only `skills/r2-disassembly.md`
  modified; the four bullets are under a new `## Rules` section there.
- Verified facts: `AGENTS.md` diff is empty again; the r2 skill contains the
  rules.
- Guesses: none.
- Ruled out: Editing `AGENTS.md` was a misread; user wanted the r2 skill.
- Next step: Keep using the rules when reading module33 and named symbols.

## 2026-12-28 — diagnostic logging build

- Question being answered: Can a temporary logging-only build record
  `playback_begin(argument)`, `half(STATE+0xf2)`, and `playback_active`
  without changing playback behavior?
- Command run and what it showed:
  - Added `#ifdef DIAG_LOG` logging in `playback/session.c`; normally writes
    one 19-byte line to root `DIAG.TXT` (exFAT) or `DIAG    TXT` (FAT):
    `argument meta\r\n` as two 8-digit hex words.
  - `rm -rf out/playback && tools/build_playback.sh` (normal) showed
    `text 27880, bss 27952`, byte-identical payload SHA256
    `e52026fc...f4840` to baseline.
  - `rm -rf out/playback && DIAG_LOG=1 tools/build_playback.sh` showed
    `text 28152, bss 27952`; Unicorn emulation of `playback_begin` with file
    APIs hooked showed calls delete/create/write/close and buffer
    `00000000 00000063\r\n` (argument 0, f2 99), unchanged SP.
- Verified facts: normal build is byte-for-byte unchanged; diagnostic build
  fits exactly under the `0x6e00` code staging limit and below
  `0x0309fff0`; emulated write emits the expected 19-byte line.
- Guesses: whether file creation succeeds on the user's actual root volume
  remains unverified; any failure would leave no diagnostic file.
- Ruled out: `dbg_printf`/`CFWLOG.TXT` as a readable diagnostic route
  (UART output / refresh overwrites playback RAM); static `0x0308301e` hook
  is not the direct `playback_begin` caller.
- Next step: Give the user the dated diagnostic image/recovery pair and
  scenario list, then read `DIAG.TXT` results.

## 2026-12-28 — diagnostic image pair

- Question being answered: Which image/recovery pair is the Phase 1
  diagnostic build?
- Command run and what it showed: `DIAG_LOG=1 make audiobook
  AUDIOBOOK_DATE=20261125` produced `out/audiobook/NANOV170.IMG` dated
  `20261125` (SHA256 `af1e8344...7d286eb`) and recovery dated `20261126`
  (SHA256 `2170a585...c5e6f1`); both CRC/header checks pass. Copied to
  `out/diagnostic-20261125/` without overwriting the installed-image
  reference files in `out/audiobook/`.
- Verified facts: info reports build dates 20261125 and 20261126; both pass
  CRC and header-copy checks.
- Guesses: none.
- Ruled out: overwriting `out/audiobook/` historical images.
- Next step: User flashes 20261125 custom image (or uses recovery if needed)
  and reads `DIAG.TXT` after each scenario.

## 2026-12-28 — end-of-book freeze report added to plan

- Question being answered: What new device issue was reported and how will it
  be checked?
- Command run and what it showed: User reported that on diagnostic build
  20261125, at the end of *Bhagavad Lila Part 3*, the playback screen freezes
  and only volume control and power off work.
- Verified facts (USER report): playback screen freeze at end of that book on
  build 20261125; volume control and power off remain responsive.
- Guesses: whether this is caused by the temporary diagnostic file write,
  native end-of-book handling, a blocked/overlapping lock, or an unrelated
  prior issue is unknown; no analysis performed.
- Ruled out: nothing yet.
- Next step: Follow the investigation plan added to `PLAN.md`
  ("Reported issue — end-of-book freeze"): confirm exact end state, compare
  against prior build, inspect end-of-book/auto-advance/UI path, then report
  findings and stop for approval before any code change.

## 2026-12-28 — session wrap-up

- Question being answered: What is the exact state of the Phase 1
  diagnostic work and what remains?
- Current branch and uncommitted files:
  - Main repo `main`: modified `AGENTS.md`, modified
    `skills/r2-disassembly.md`, untracked `PROGRESS.md`; pre-existing untracked
    `recon/`. `AGENTS.md` points to `PROGRESS.md` and `skills/` (specifically
    `skills/r2-disassembly.md`).
  - Diagnostic worktree `/tmp/opencode/echo-nano-diag`, branch
    `phase-1-diagnostic-logging` (based on `cce0685`): modified
    `playback/session.c` (temporary `#ifdef DIAG_LOG` logger) and modified
    `tools/build_playback.sh` (enables `-DDIAG_LOG` when `DIAG_LOG=1`).
  - Old `cleanup` worktree at `/tmp/opencode/echo-nano-cleanup` still has
    untracked `cleanup/`; not touched this session.
- Diagnostic image paths, dates, hashes (never flashed by me):
  - Custom: `out/diagnostic-20261125/NANOV170.IMG`, date `20261125`,
    SHA256 `af1e8344bc82ada6b80d569a57115d9a9b5838e3112272311d3ed66937d286eb`.
  - Recovery: `out/diagnostic-20261125/recovery/NANOV170.IMG`, date
    `20261126`, SHA256
    `2170a585931baac7564895d630f50957876b23013533ed645d86f7464dc5e6f1`.
  - Copies also exist under
    `/tmp/opencode/echo-nano-diag/out/audiobook/` with the same dates/hashes.
  - Existing `out/audiobook/NANOV170.IMG` and recovery were preserved
    (20261124 / 20261125, hashes `05ae7071...` / `d4ce1449...`).
- Test steps for the user:
  1. Boot -> Now Playing directly; read `DIAG.TXT` in the root of the active
     volume via USB.
  2. Play music -> stop -> reboot -> Now Playing; read `DIAG.TXT`.
  3. Play book -> stop -> reboot -> Now Playing; read `DIAG.TXT`.
  4. Book -> music -> stop -> reboot -> Now Playing; read `DIAG.TXT`.
  5. Reboot -> pick a song in browser, read; pick a book in browser, read.
  6. While in a book or folder, press Next/Previous and let one track
     auto-advance; read after each action.
  `DIAG.TXT` is overwritten on each player entry; its single line is
  `<argument-hex8> <meta-hex8>` where meta is bits 0-15 `half(STATE+0xf2)`,
  16-17 `playback_active`, 18-19 `pending`, bit 20 `path_armed`.
- Verified facts:
  - Normal build without `DIAG_LOG` is byte-identical to baseline payload
    (`playback.bin` SHA256 `e52026fc...f4840`, text 27880 / BSS 27952).
  - Diagnostic build fits (`text 28152 / BSS 27952`, payload 28152 <= 0x6e00)
    and Unicorn emulation of `playback_begin` showed file API delete/create/
    write/close with line `00000000 00000063\r\n` and unchanged SP.
  - Both diagnostic images pass `rknano_fw.py info` CRC/header-copy checks
    and show dates 20261125 / 20261126.
  - Repo skill rules were added to `skills/r2-disassembly.md`.
- Unknown / guesses:
  - Actual `argument` values on hardware for every scenario remain unknown.
  - Whether root file creation succeeds on the user's volume is unverified;
    if it fails, `DIAG.TXT` will not appear.
  - Whether the diagnostic image boots on hardware is unverified.
  - No hardware action was performed; no test suite was rerun after the
    diagnostic branch change (normal payload was byte-identical).
  - Did I check what sets `r0` before the hook? **No** — callers of
    `0x030827ba` that set `r0` were not traced/checked here; only the existing
    hook path (`0x03083024` -> `playback_begin`) is documented.
- Ruled out: using `dbg_printf`/`CFWLOG.TXT` as the readable diagnostic path;
  overwriting the preserved `out/audiobook/` baseline images.
- Still needs committing:
  - Main repo: `AGENTS.md` (PROGRESS + skills pointers), `skills/r2-disassembly.md`,
    and `PROGRESS.md` if the log is to be tracked; `recon/` stays untracked
    unless deliberately added.
  - Diagnostic branch: commit `playback/session.c` and
    `tools/build_playback.sh` if preserving the diagnostic build on that
    branch; do not merge into `main` without deciding it is temporary.
  - Built images (`out/`) remain gitignored and must not be committed.
- Next single task: interpret the user's `DIAG.TXT` results, update the
  design and stop for approval (do not implement).
