# PLAN — Echo Nano custom firmware (hard fork of pkronstrom/echo-nano-audiobooks)

FiiO Echo Nano HW 1.0.0 / SW V1.7.0. This is an independent hard fork. Upstream
compatibility and the original author's style are not goals. Credit
pkronstrom/echo-nano-audiobooks and NaniteCFW (Marek Pleskac) in README.md.

Legend: **VERIFIED** = I ran the command or read the code/output and confirm it.
**CLAIM** = read in docs/AGENTS.md/recon; not personally confirmed by me.
**USER** = confirmed by you (device or build).

---

## 1. Current state

### Committed (main)
- Commit `a761cba` "Memory cleanup and GCC 14 toolchain compatibility"
  (`git log --oneline -3`, `git show --stat HEAD`).
  - Deleted 4 dead text files (~16 B), never called, not in HOOKS:
    `playback/global_key.S`, `playback/hooks/global_key_return_636f2.S`,
    `playback/hooks/global_key_return_63b84.S`,
    `playback/hooks/global_key_return_63c48.s`.
  - Guarded host-test-only speed functions (~212 B) behind `SPEED_FIRMWARE_MINIMAL`:
    `experiments/audiobook_speed/speed.c` (`#ifndef SPEED_FIRMWARE_MINIMAL`),
    `playback/speed_core.c` (`#define SPEED_FIRMWARE_MINIMAL` before `#include`).
  - Replaced absolute `b.w <addr>` / `bl <symbol>` branches with register-safe
    encodings (`movw/movt/blx r12` or `ldr pc,[pc,#0] + .word`) in:
    `playback/screenoff_key.S`, `playback/speed_status_bridge.S`,
    `browser_sort/bridges.S`.
  - 9 files changed, 43 insertions, 49 deletions.
- Stock image `NANOV170.IMG` at repo root (gitignored, not committed),
  SHA-256 `54a45d233a23c3ce142d1da9c093cc40c46eba417aa91fe915ee867726f4a116`
  (matches README gate, V1.7.0).

### Built (local GCC 14.2.1 — your toolchain)
- `out/audiobook/NANOV170.IMG` (custom, date 20261124),
  SHA-256 `05ae7071d578f6bccf91fbf134225ad9e8336bc45d6f1da205e59adafc22563b`
  (`make audiobook AUDIOBOOK_DATE=20261124`, exit 0).
- `out/audiobook/recovery/NANOV170.IMG` (stock, date 20261125),
  SHA-256 `d4ce14490aa4e8605e21b5a9f9a423e887ce5ae0494948da076299db65e76e10`.
- Playback payload: 27,880 text + 27,952 BSS = 55,832 B, within
  `0x03092400..0x0309fff0` boundary.

### Tested (host only)
- All 616 host tests pass with GCC 14.2.1
  (`.venv/bin/python -m unittest discover -s tests -v`).

### Device confirmed (USER)
- Commit `a761cba` (current `main`) is **flashed and boots fine** — no startup
  problem on your device. Startup hang/loop reports were the previous author's;
  keep only as a short historical note.
- `a761cba` behaves identically to `a478b2` on device.
- Speed at 1.5x/2x: **no crackle** on your low-bitrate files (contradicts the
  earlier AGENTS.md claim of crackle; may be bitrate-dependent).
- **Now Playing after reboot** is a real bug: opens the last book as plain music
  (no chapter, no bookmark, no saved speed). Audiobooks → Continue works.
- **Bookmark gesture**: Volume Down double-press returns "Bookmark failed";
  saving via the menu works. This worked on v0.1 per your report.
- **Bookmark delete**: you can open the list, select a mark, Play/Pause jumps,
  hold Play/Pause goes back, Vol Up/Down selects — but don't know the delete key.
- **Automatic book preparation never worked on device** — books needed
  `tools/prepare_book.py` on a computer.
- **End-of-book freeze (diagnostic build 20261125)**: at the end of
  *Bhagavad Lila Part 3*, the playback screen freezes; only volume control and
  power off work. Root cause unknown; planned to check it out (see
  "Reported issue — end-of-book freeze" below).

### Uncommitted (working tree)
- `recon/` directory (7 files): untracked, intentionally not committed.
- `PLAN.md` (this file): untracked.
- No other modified files.

### Branches and worktrees
- `main` at `a761cba` (current).
- `cleanup` branch at `a478b2a`, worktree at `/tmp/opencode/echo-nano-cleanup`
  (`git worktree list`). The cleanup worktree still fails to build with GCC 14
  (absolute `b.w` relocation error) because the GCC 14 fixes exist only on `main`.
  Do not merge `cleanup` into `main`; its fixes are already in `a761cba`.
- Remotes: `origin/HEAD -> origin/main`, `origin/main`, `origin/screenoff-seek`,
  `upstream/main`.

---

## 2. Code research answers (no source changes)

### Which button deletes a bookmark? (from code)
`playback/book_menu.c` `book_menu_event()`:

| View | Action | Button | Result |
|------|--------|--------|--------|
| MARKS | select a mark | Play/Pause (`0x40000040`) | → MARK_ACTION, choice=0 ("Play bookmark") |
| MARK_ACTION | cycle choices | Vol Up (`0x40000004`) / Vol Down (`0x40000008`) | toggles "Play bookmark" (0) / "Delete bookmark" (1) |
| MARK_ACTION | act on choice | Play/Pause (`0x40000040`) | choice 0 → play bookmark; choice 1 → → DELETE_CONFIRM |
| DELETE_CONFIRM | cycle choices | Vol Up / Vol Down | toggles "Cancel" (1, safe default) / "Delete bookmark?" (0) |
| DELETE_CONFIRM | confirm | Play/Pause (`0x40000040`) | choice 0 → `book_preview_delete(selected_mark)` = **DELETE**; choice 1 → cancel |

**The delete button is Play/Pause** on the DELETE_CONFIRM screen when
"Delete bookmark?" (choice 0) is selected.

### Volume Down double-press "Bookmark failed" bug
- `git diff a478b2 a761cba` shows **zero bookmark-related changes** — the bug is
  not from the cleanup commit. It exists in both.
- Gesture path: `playback/hooks/bookmark_gesture.S` (patch at `0x03052d68`)
  checks `playback_active==1` and payload magic `ENP2`, then calls
  `playback_bookmark_bridge` (`playback/bridge.S:176`) →
  `playback_request_bookmark()` (`playback/session.c:288`) → sets
  `bookmark_pending` → `playback_bookmark_poll()` (`session.c:301`) →
  `bookmarks_change(~0u, position, ms)` → `feedback_result(notice, >=0)`.
- "Bookmark failed" means `bookmarks_change` returned < 0 (count >= 60,
  invalid playlist fingerprint, invalid magic/CRC, or write failure).
- **To fix:** compare v0.1.0 gesture code vs current — find what changed in
  the gesture trigger or the feedback path. The user says v0.1 worked; current
  does not. `git diff v0.1.0 a478b2 -- playback/*` shows no bookmark file
  changes, so the regression may be in a shared native hook or the `fb`
  (far branch) target at `0x030686e0`.

### Automatic book preparation — firmware code to remove
Located in `browser_sort/adapter.c`:
- `browser_prepare_book()` (line 315–396, ~80 lines): creates BOOK.M3U/RSM/BMK
- `browser_book_event()` (line 433–466): calls `browser_prepare_book()` at line 454
- `eligible()` (line 398–432): checks if a folder is a candidate
- PREP writer struct, `preparing` flag, `guarded_writer_*`, companion checks
- Tests that depend on it: `test_auto_book_preparation_arm.py`,
  `test_auto_book_gate_arm.py`, `test_bookmark_session_arm.py`,
  `test_bookmarks_arm.py`, `test_player_bookmark_jump_arm.py`
- `tools/prepare_book.py` (host tool) is **separate** — keep it, do not touch.
- Space freed estimate: `browser_prepare_book` + `eligible` + prep section of
  `browser_book_event` + PREP state ≈ 200–300 lines of C in `adapter.c`.
  Browser payload is currently 13,960 text + 5,320 BSS; removal should free a
  few hundred bytes. Measure exactly with `nm -g --print-size` before/after.

### Volume control (read-only research, blocks sleep timer)
- No resident volume API in `playback/`. Volume is entirely native.
- Known addresses: `0x0300d81a` = pause state (0=playing, 3=paused),
  `0x0300d85c` = STATE block, `0x0300d144` = TICKS (100 Hz).
- Need to find: native volume register/setter address, min/max range, whether
  a software fade can be applied resident-side or must call a native setter.
- Search candidates: native mixer registers near `0x0300d8xx`, module 33
  (MusicService), codec clock table at `0x03076324`.
- Do this **early and read-only** — it blocks the sleep-timer phase.

---

## 3. Contradictions removed or kept

| Contradiction | Resolution |
|---------------|------------|
| Startup hang/loop reported vs your device boots fine | Remove as blocker. Keep one-line historical note: "earlier author-reported startup anomaly; not observed on a761cba/a478b2." |
| Speed crackle claimed (AGENTS.md) vs no crackle on your low-bitrate files | Keep speed as "unverified on high-bitrate files"; your low-bitrate files work. |
| Bookmark saving works vs "Bookmark failed" on Vol Down double-press | Gesture path broken; menu path works. Investigate. |
| Automatic preparation claimed vs never worked on device | Remove auto-prep from firmware; keep `tools/prepare_book.py`. |
| Delete button unknown vs code shows Play/Pause on DELETE_CONFIRM | Document the delete flow in user-guide. |

---

## 4. Phases (new order)

Order: Phase 0 → Now Playing → bookmarks → remove auto preparation → sleep timer → cleanup and docs → power saving last.
Move auto-prep removal earlier if the space is needed for features.

### Phase 0 — Read-only volume control research (blocks Phase 4 sleep timer)
- Branch: `phase-0-volume-research`
- Scope: Find the native volume control (register/memory address, range, setter)
  so the sleep-timer fade can be implemented. Read-only — no source changes,
  no build, no device operations beyond reading existing code/docs.
- Files: `playback/speed.c`, `playback/session.c`, `playback/bridge.S`,
  `docs/screenoff-key-investigation.md`, `recon/sleep-timer.md`,
  `docs/speed-native-codec-audit.md`.
- Known addresses (from code): `0x0300d81a` = pause state (0=playing, 3=paused),
  `0x0300d85c` = STATE block, `0x0300d144` = TICKS (100 Hz).
- Search candidates: native mixer registers near `0x0300d8xx`, module 33
  (MusicService), codec clock table at `0x03076b2c`/`0x03076324`.
- Risks: No resident volume API found in `playback/` yet — fade may be
  impossible resident-side without a native hook.
- Automated tests: none (read-only research).
- Device tests (USER): none for this phase.
- Gate for phase 1: volume control located OR documented as not-found (sleep
  timer then deferred). Phase 1 does not depend on this.

### Reported issue — end-of-book freeze (diagnostic build 20261125)
- Observation (USER): when *Bhagavad Lila Part 3* reaches the end of the book,
  the playback screen freezes. Volume control and power off still work; other
  controls do not recover the screen.
- Scope: check it out before changing playback behavior.
- Investigation plan:
  1. Confirm the exact end state: last track ends naturally, auto-advance, or
     last-track stop; what remains displayed.
  2. Check whether the freeze correlates with the temporary diagnostic build
     20261125 only (its only change is the `DIAG_LOG` root-file write at
     `playback_begin`), or whether it also reproduces on the prior build.
  3. Inspect end-of-book, auto-advance and queue-exhaustion paths in
     `playback/session.c`, `playback/runtime.c`, `playback/queue.c`, and the
     native UI redraw/loop path for a lockup (blocked FS lock, infinite loop,
     or final-screen state).
  4. Report findings and proposed fix to the user; stop for approval before
     implementation.
- No code changes for this issue until findings and design are approved.

### Phase 1 — Now Playing fix
- Branch: `phase-1-now-playing`
- Scope: Persist whether the last session was a book or music. On direct Now
  Playing entry after reboot, restore the book only if the last session was a
  book; otherwise open as music (current native behavior). Hook the Now Playing
  open/resume entry to arm `playback_launch_path(path, 0, 0, signature)` when
  `playback_active == 0` and a valid last book exists and last session was a
  book. Test both paths (book and music) on device.
- Files: `playback/session.c`, `playback/last_book.c`, `playback/resume.c`,
  plus one new assembly hook (address UNKNOWN — needs disassembly of Now Playing
  entry; candidates `music_enter` module 33 `0x030827ba` → `0x3083024`,
  native prepare `0x03082732`).
- Risks: Hook address unknown; `playback_prepare()` re-entry safety; guard must
  be `playback_active==0 && last_book_get() valid && last session was book`.
- Automated tests: session/last_book/resume tests; new Unicorn test for hook.
- Device tests (USER): reboot → open Now Playing directly → confirm book resume
  with chapter/speed OR music playback depending on last session.
- Gate for phase 2: both book and music Now Playing restore correctly on device.

### Phase 2 — Bookmarks (fix gesture + delete UX)
- Branch: `phase-2-bookmarks`
- Scope:
  a) Fix Volume Down double-press "Bookmark failed" — compare v0.1.0 gesture
     code vs current, find regression in trigger/feedback path.
  b) Make delete button discoverable (documented as Play/Pause on
     DELETE_CONFIRM → "Delete bookmark?"; consider UI hint).
  c) The bookmark list opened from **Now Playing** must offer the same actions
     as the one under Audiobooks: Play bookmark by default, Delete bookmark
     with confirmation. Reuse the existing `book_menu.c` code. After a delete,
     return to the bookmark list without interrupting playback.
- Files: `playback/hooks/bookmark_gesture.S`, `playback/bridge.S`,
  `playback/session.c`, `playback/book_menu.c`, `playback/book_preview.c`,
  `playback/bookmarks.c`.
- Risks: Gesture regression may be in shared native hook (`fb 0x030686e0`);
  delete UX change may alter binary (flag for device test).
- Automated tests: existing bookmark tests (open/get/change/delete/CRC);
  keep all bookmark test coverage.
- Device tests (USER): Vol Down ×2 → "Bookmark saved" visible; delete flow
  works and is durable; Now Playing bookmark list behaves like Audiobooks list.
- Gate for phase 3: bookmark gesture works; delete confirmed on device.

### Phase 3 — Remove automatic book preparation from firmware
- Branch: `phase-3-remove-autoprep`
- Scope: Remove `browser_prepare_book()`, `eligible()`, prep section of
  `browser_book_event()`, PREP state and guarded_writer usage from
  `browser_sort/adapter.c`. Keep `tools/prepare_book.py` (host tool) untouched.
  Only update tests that depend on auto-prep; **keep all bookmark test
  coverage** intact. Measure space freed.
- Files: `browser_sort/adapter.c`, tests `test_auto_book_preparation_arm.py`,
  `test_auto_book_gate_arm.py` (and any test importing preparation).
- Risks: Auto-prep tests will fail — update or remove only those. Bookmark tests
  untouched. Binary changes (flag for device test if browser behavior changes).
- Automated tests: measure space freed with `nm -g --print-size` before/after;
  remaining tests must still pass; all bookmark tests must pass unchanged.
- Device tests (USER): confirm browser still works without auto-prep (you use
  `tools/prepare_book.py` anyway).
- Gate for phase 4: space freed measured; build + tests green.

### Phase 4 — Sleep timer with fade
- Branch: `phase-4-sleep-timer`
- Scope: Presets 5/10/20/30 min; on expiry fade volume to 0 over 30 s, then
  pause, stay on; Play/Pause during fade restores volume and restarts timer
  (no pause); never save faded volume. **Blocked until volume control found**
  (Phase 0 research).
- Files: `playback/` (new sleep-timer module), volume control discovery.
- Risks: **Blocked until Phase 0 volume control is found** — fade may be
  impossible resident-side without a native hook. Play/Pause hook must coexist
  with screen-off fix.
- Automated tests: tick-based timer logic (TICKS `0x0300d144`); fade state
  machine; no flash writes of faded volume.
- Device tests (USER): volume control discovery first; then presets, fade,
  Play/Pause-during-fade, expiry.
- Gate for phase 5: sleep timer implemented or explicitly deferred with reason.

### Phase 5 — Cleanup and docs (real repo cleanup)
- Branch: `phase-5-cleanup-docs`
- Scope: Real repo cleanup after features:
  - Consolidate ~60 docs into few files (README.md, docs/user-guide.md,
    docs/development.md, docs/recovery.md, CHANGELOG.md).
  - Shorten AGENTS.md (device safety rules only; move history to docs/recovery.md).
  - Remove stale/contradictory statements; keep recovery image steps.
  - Tidy `out/`: remove stale intermediate build artifacts; keep only the last
    flashed custom image and the matching recovery image.
  - Simplify `Makefile`: remove redundant targets, keep `check`, `build`,
    `recovery`, `audiobook`, `test`, `clean`.
  - Restyle code in small separate commits, never mixed with behavior changes.
  - Require byte-identical images where possible; flag renames/moves that change
    the binary for device test.
- Files: all docs, AGENTS.md, Makefile, out/, source for restyle.
- Risks: Restyle that changes binary needs device test. Deleting `out/` artifacts
  is safe (rebuildable) — keep the flashed image and its recovery image.
- Automated tests: 616/616 after any source change; build exit 0.
- Device tests (USER): any binary-changing restyle.
- Gate for phase 6: docs complete; only verified-or-planned behavior claimed.

### Phase 6 — Power saving (last)
- Branch: `phase-6-power-saving`
- Scope: Separate, dated A/B experiment. `POWER_SAVE=1` opts into
  `patches/power_clocks.patch` and `patches/power_idle.patch`; both excluded by
  default (`POWER_SAVE ?= 0` in Makefile).
- Files: `Makefile`, `patches/power_clocks.patch`, `patches/power_idle.patch`.
- Risks: Lower decode clocks could worsen speed crackle; WFI-with-screen-on
  could lose wheel steps. Neither built or flashed by this fork.
- Automated tests: build with `POWER_SAVE=1`; power-patch regions vs stock.
- Device tests (USER): A/B battery and wheel responsiveness — only after
  audiobook/resume/speed stable.
- Gate: released as dated A/B-tested option or left off by default.

---

## 5. Proposals for your approval

### 5.1 Coding and documentation style
- Coding: follow existing file conventions (`.syntax unified`, `.thumb` for asm;
  K&R-ish C, 4-space indent). No large refactors. Restyle in small, separate
  commits, never mixed with behavior changes.
- Documentation: short, plain ASCII Markdown (no bold, emojis, em-dash,
  en-dash). Each fact lives in one place. Mark planned features as planned.
  Document only behavior verified in code or confirmed by you.
- **README.md is for device users:** features, controls, how they behave,
  install, basic build steps. Must be usable without an agent. No reverse-
  engineering or hook-address detail.
- **Development knowledge goes in skills/, AGENTS.md, and self-documenting
  code:** hook addresses, r2 workflow, build failure causes, memory layout,
  toolchain quirks. Not in README.md.
- **Project goal: single README + self-documenting code.** Code explains itself;
  docs explain *why* and *how to use*.
- **AGENTS.md cleanup:** Move historical incident reports to docs/recovery.md or
  archive them; keep AGENTS.md short (device safety rules only). Needs your
  approval before changing.
- Commit messages: imperative, one per logical change; behavior changes never
  mixed with restyle/rename.

### 5.2 Repo layout (standard and clean)
Proposed clean layout:
```
NANOV170.IMG          (stock input, gitignored, never committed)
LICENSE
README.md             (single README: what, device, features, build, install,
                      recovery, credits)
AGENTS.md             (short: device safety rules only)
Makefile              (build entry point)
patches/              (data + Thumb-2 patches)
src/                  (resident C blob for library refresh overlay)
playback/             (RAM-resident audiobook code + hooks)
browser_sort/         (file-browser overlay: sorting only — auto-prep removed)
experiments/          (host-only PCM speed prototype — NOT linked into firmware)
tools/                (build, patch, image tools; keep prepare_book.py)
tests/                (host + ARM/Unicorn tests)
skills/               (agent skills: r2-disassembly, etc. — not gitignored)
docs/                 (few files: user-guide, development, recovery, changelog)
recon/                (untracked working-tree notes — not committed)
out/, builds/         (gitignored build output)
```
- `.gitignore` already excludes `out/`, `builds/`, `*.IMG`, `__pycache__/`,
  `docs/plans/`, `MASTERPLAN.md`. Keep `recon/` untracked.
- Never commit FiiO firmware (`*.IMG` is gitignored).
- Keep LICENSE text, copyright notices, git history. Credit upstream and
  NaniteCFW in README.md. Check for other license terms in included code.

### 5.3 Project name: Echo Nano Audiobooks

Descriptive, continues upstream repo name, clearly states device + purpose.
Used in README.md and any release artifacts.

### 5.4 Agent skills

Skills live in `skills/` (not gitignored, committed to the repo). They encode
workflows worth not rediscovering on another machine:

- `skills/r2-disassembly.md` — r2 workflow for disassembling stock firmware
  modules, verified hook addresses, guessed/unknown items, safe test approach.
  Created during Phase 1 analysis; update as new findings accumulate.

Add new skills here when a non-trivial reverse-engineering or build workflow is
established. Each skill is a markdown file; no source code changes.

---

## 6. Old docs — keep / merge / delete

Keep very few docs; merge or archive the rest. Before any deletion, move hook
addresses, recovery steps, and hardware findings into the appropriate kept doc.

Aim for five or six docs total.

| Doc | Decision | Reason |
|-----|----------|--------|
| `docs/recovery-lessons-2026-10-14.md` | Keep | Device safety canon — read before any device operation |
| `docs/device-test-and-restore.md` | Keep | Recovery image steps + historical install procedure |
| `docs/playback-memory-layout.md` | Keep | Memory boundaries and hooks source of truth |
| `docs/screenoff-key-investigation.md` | Keep | Hook addresses §13, dead-code inventory §14 |
| `docs/baseline.md` | Keep | Build profile, toolchain pin (GCC 14) |
| All other ~55 docs | Merge / archive / delete | Fold unique findings into user-guide/development; delete stale or superseded items (auto-prep docs, TEST-TOMORROW.md, etc.) |

New docs to write (documentation phase): README.md, docs/user-guide.md (with
per-screen button tables), docs/development.md, docs/recovery.md, CHANGELOG.md.

---

## 7. Questions only you can answer

1. **AGENTS.md cleanup:** Approve shortening it to device safety rules only,
   moving history to docs/recovery.md?
2. **Repo layout:** Approve the consolidated layout (few docs, keep
   tools/prepare_book.py)?
3. **Phase order:** Approve Phase 0 → Now Playing → bookmarks → remove auto-prep
   → sleep timer → cleanup/docs → power saving? Move auto-prep removal earlier
   if space is needed.
4. **Build date:** For any build you want flashed, give me a date newer than the
   image on your player; I will give the recovery image a later date.

Decided (no longer questions):
- Project name: **Echo Nano Audiobooks**.
- Toolchain: **GCC 14 only** (local GCC 14.2.1).
- Releases: **skipped** — single user, public GitHub repo, never commit FiiO
  firmware or built images; keep license notices and credits.

## Next step

PLAN.md is approved. Phase 1 (Now Playing fix) begins now on branch
`phase-1-diagnostic-logging` (time-boxed): create a logging-only build that
records `argument`, `half(STATE+0xf2)`, and `playback_active` at the
`0x0308301e` hook via `dbg_printf`. Output goes to `CFWLOG.TXT` on the device.
No playback behavior changes. Static analysis findings first (see below for the
trace). You provide a build date newer than your player's image; recovery gets a
later date. Never flash.

### Static analysis results (no source changes)

**Hook at `0x0308301e` (module 33):** replaces `ldrb.w r0,[r7,0x6d]`. The patch
branches to `playback_settings_bridge` which re-executes that instruction and
jumps to `0x0308319c`. Separately, patch code at `0x03083024` saves `r0` from
the stack (`ldr r0,[sp]` after `push {r0-r3,r12,lr}`) and passes it as
`argument` to `playback_begin()`.

**What sets r0 before the hook:** One visible path reaches `0x0308301e` via
`0x2ba0: ldrh.w r0,[sl,0xf2]` then `cmp r0,#0x63` / `beq 0x2bae`. When taken,
`r0 == 0x63` (decimal 99, same as `STATE+0xf2` book-session marker) — but this
could be coincidence. `sl = 0x0300d164` (loaded at offset `0x29ec` from
`[0x2b1c]`), so `[sl+0xf2] = 0x0300d256` — **different** from `STATE+0xf2 =
0x0300d94e`. Cannot prove they're related.

**Other incoming paths to `0x0308301e`:** Not fully traced. `0x2bae` is reached
via `0x2ba6: beq 0x2bae` only in visible disassembly, but static analysis can't
exclude other entry points.

**Conclusion:** Static analysis **cannot prove** what `argument` is for each
scenario (boot Now Playing, browser music, browser book, next/prev, auto-advance).
A logging-only diagnostic build is needed.

**Logging build plan:**
- Branch: `phase-1-diagnostic-logging`
- Temporary patch in `playback/hooks/settings.S` calling `dbg_printf` (`0x03071e28`)
  with `argument`, `half(STATE+0xf2)`, `playback_active`
- Output: `CFWLOG.TXT` in storage root (`src/cfw.c:122-132`)
- Safe from hook context: TBD (verify `dbg_printf` preserves registers)
- You run scenarios, read `CFWLOG.TXT` via USB, report values

**Scenarios for you to test (once logging build exists):**
1. Boot → Now Playing directly (record `argument` value)
2. Play music → stop → reboot → Now Playing directly
3. Play book → stop → reboot → Now Playing directly
4. Book → music → stop → reboot → Now Playing directly
5. Reboot → pick a song in the browser (record `argument`)

Stop before any playback behavior change — wait for your diagnostic results
before implementing the fix.
