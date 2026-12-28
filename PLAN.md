# PLAN

FiiO Echo Nano HW 1.0.0 / SW V1.7.0 hard fork. Decisions: GCC 14.2.1 only, no
GitHub workflows/releases, project name Echo Nano Audiobooks, credit
pkronstrom/echo-nano-audiobooks and NaniteCFW in README.

## Current baseline

- Pre-cleanup main at 74d056d; GCC 14.2.1 build is reproducible. Build date
  20261124 gives custom 05ae7071...fc22563b and recovery d4ce1449...5e76e10.
- Resident payload 27,880 text + 27,952 BSS = 55,832 B, 472 B below 0x0309fff0.
  Browser 14,012 text + 5,320 BSS (includes auto-prep still to remove).
- 607 host/ARM tests pass in 67 modules; the parallel runner in
  tools/run_tests.py completes the full suite in about 5.7 minutes on 4 workers
  (about 9.3 minutes serially).
- a761cba was flashed and boots on the user's device; 20261205 screen-off seek
  checklist was completed by the user (book seek, play/pause, folder/music
  native skip, other buttons).
- 20261125 diagnostic build was used on device and produced the DIAG.TXT
  results in docs/development.md.
- User reports: speed 1.5x/2x has no crackle on their low-bitrate files; book
  Continue works; automatic preparation failed on their card (host
  prepare_book.py is required).

## Completed step 1: build-neutral cleanup

- Docs reduced to README, docs/user-guide.md, docs/development.md,
  docs/recovery.md and this short plan; old status/checkpoint docs, recon/,
  diag/, PROGRESS.md removed.
- Icon data reduced to assets/icons.json (bitmaps + targets only); tools/icons.py
  and tests/test_icons.py; no license or SVG icon sources.
- GitHub workflows, release packaging and release tests/tools removed.
- Firmware sources untouched; rebuild with AUDIOBOOK_DATE=20261124 matched
  baseline byte-for-byte for custom image, recovery image, playback payload and
  browser overlay. Full suite passed all 607 tests.
- README and guides rewritten for the Echo Nano Audiobooks project; make test
  uses tools/run_tests.py to run test modules across CPU cores.

## Open bugs and tasks (in order)

1. Step 2 cleanup and unwanted-change audit:
   - Audit firmware changes after commit a761cbaead09a15d919fc8bb58a3dd910638f83d.
     Main commits cce0685, b6f97d9 and 74d056d only touch docs, skills and PLAN.
     Branch phase-1-diagnostic-logging (37f9d9e, worktree
     /tmp/opencode/echo-nano-diag) adds temporary DIAG_LOG code in
     playback/session.c and tools/build_playback.sh; undo/remove those
     diagnostic edits. Check any other firmware edits after a761cba; ask the
     user if in doubt.
   - Remove automatic book preparation from firmware: remove
     browser_prepare_book, eligible, PREP state/writer imports and prep branch
     from browser_sort/adapter.c; remove experiments/auto_book_prepare and
     experiments/native_file_creation and their build/test dependencies. Keep
     tools/prepare_book.py. Measure browser bytes freed; run full tests/build;
     one device check later (2-3 test rounds total available).
2. End-of-book freeze: user report on 20261125 diagnostic build at end of
   Bhagavad Lila Part 3; volume and power still work. Confirm last-track /
   auto-advance/queue-exhaustion state, check whether it reproduces without
   DIAG_LOG, inspect playback/session.c, queue.c, runtime.c and native redraw.
   Report findings before changing playback behavior.
3. Now Playing after reboot: book opens as plain music. Diagnostics:
   playbook-reboot-nowplaying meta 00000063 (f2=0x63, active=0, pending=0);
   music cases 00000001; book auto-advance 00050063. Existing playback_prepare
   hook/book_load path can restore a valid last book when active==0 and
   pending==0; avoid touching music behavior. Tests + device check.
4. Bookmarks: Volume Down double-press reports Bookmark failed while menu
   save works; check missing/corrupt BOOK.BMK and gesture capture/feedback
   path. Ensure bookmark list opened from Now Playing has Play/Delete parity
   with Audiobooks list, completion without interrupting playback. Delete flow
   is documented in docs/user-guide.md (Play/Pause, Vol Up/Down, confirm).
5. Sleep timer with fade (only after bugs): presets 5/10/20/30 min; fade over
   30 s then pause and stay on; Play/Pause during fade restores volume and
   restarts timer; never save faded volume. Blocked: no native volume control
   found yet. Timebox discovery; drop if not found quickly. Known: TICKS
   0x0300d144 (100 Hz), pause state 0x0300d81a, native pause 0x030816ee,
   resume 0x03081f10.
6. Optional last: power saving A/B (POWER_SAVE=1); excluded by default.

## Constraints

- No device writes or flashing by the agent without explicit approval; use
  the safety rules in docs/recovery.md. Only 2-3 device test rounds total.
- Never raise memory boundaries or touch bootloader; free static space first.
- Keep host tests/bookmark coverage intact; cleanup/renames must stay
  build-neutral; behavior changes separate from restyle.
- Keep docs short and single-purpose; no new status/checkpoint files.
- Any firmware changes after a761cbaead09a15d919fc8bb58a3dd910638f83d are
  likely unwanted; check them and ask the user if in doubt.
