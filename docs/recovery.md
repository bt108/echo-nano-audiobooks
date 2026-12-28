# Recovery and device history

Rules and incident history for installing or recovering Echo Nano Audiobooks.
Read this before any firmware build staged for installation or any device
operation.

Related documents:
[README.md](../README.md),
[User guide](user-guide.md),
[Development guide](development.md).

## Device baseline

| Item | Value |
|---|---|
| Device | FiiO Echo Nano, hardware 1.0.0 |
| Stock firmware | V1.7.0 only |
| Stock image | `NANOV170.IMG`, 11,534,340 bytes, date 20260824 |
| Stock SHA-256 | `54a45d233a23c3ce142d1da9c093cc40c46eba417aa91fe915ee867726f4a116` |
| Bootloader | Not changed by the patches; the build refuses other stock images |

## Install and recover

1. Copy NANOV170.IMG for the custom build to the root of internal storage (not
   the SD card), safely eject, and restart. The loader boots the valid slot
   with the newest date. The custom date must be newer than the installed
   firmware; the recovery image must be newer still.
2. Keep a matching stock recovery image dated one day or more after the custom
   image (`make audiobook` creates it in out/audiobook/recovery/). To make a
   newer one later: `make recovery DATE=YYYYMMDD` (writes
   out/recovery/NANOV170.IMG).
3. If the player still boots, copy the later-dated stock recovery image to
   internal storage and restart. Verify the destination hash, safely eject,
   and watch for the update screen.
4. If it does not boot, copying a file will probably not help. Both application
   regions are replaced, so there is no automatic stock fallback. Long Power
   (about 10 s) is a forced restart, not a guaranteed power-off. A black screen
   does not prove recovery; verify USB enumeration. Normal storage is
   071b:3203; recovery Loader is 2207:262d. On macOS, approve the accessory
   prompt if needed.
5. Re-identify the USB device and mounted disk on every connection; disk
   numbers and volume names change. Remove the microSD card for initial boot
   tests and keep user data backed up separately.

> [!WARNING]
> Never erase flash, download a loader, or bulk-restore a large logical dump as
> a shortcut. A retained 476 MiB logical USB dump is not a bootloader or
> full-chip backup. No guaranteed unbrick procedure is validated. Do not repeat
> old button combinations blindly; record screen behavior, exact gesture, USB
> mode and evidence first.

## Incident history and lessons

- 2026-10-13: P4a (01c28d12...94b494) boot-looped with a repeating logo after
  passing 145 host checks. Normal USB storage still worked, but copying a
  later-dated stock image did not install because both application regions
  still held P4a. After recovery Loader access was established, both complete
  11 MiB application regions were written with a later-dated stock image
  (second region first, each byte-verified). The user confirmed the normal
  menu returned. Do not reuse P4a or older archived candidates.
- Recovery evidence is intentionally ignored by Git under builds/device-check/
  and builds/; preserve local logs, manifests and images there. Firmware,
  device dumps and private filesystem contents must never be committed.
- Host tests, emulation and review are not boot acceptance. P4a passed them
  and still failed on hardware.
- The initial loader read a partial final sector incorrectly; for payloads
  whose length was not sector-rounded, the tail was corrupted while the call
  reported success. The fix rounds the read up to whole sectors and checks
  padding/BSS bounds. A later menu-bypass diagnostic reached the menu but
  froze after Shuffle; it is not a validated workaround. The 20261017
  sector-rounded loader fix booted and remains part of the loader design.
- 2026-10-16: candidate 20261110 invalidates the payload header at application
  entry 0x030660ca before callbacks (32-byte stub) to prevent retained RAM
  from accepting an older payload.
- Later installs: 20261118 opened books and seeking past one hour seemed to
  work; 20261120 showed a UI bug (stale author/footer pixels, fixed offline in
  20261122); 20261025/20261027 speed candidates were tested with speed/audio
  user feedback. 20261203 screen-off seek was superseded the same day by
  20261205 after physical play/pause failed with the screen off; the user
  completed the 20261205 checklist (book seek, play/pause, folder/music native
  skip, other buttons). Current source builds with GCC 14.2.1; a761cba was
  reported flashed and booting on the user's device.
- 20261125 diagnostic build (temporary DIAG_LOG in playback/session.c) was
  used for Now Playing/auto-advance traces. The user reported an end-of-book
  freeze at the end of Bhagavad Lila Part 3 on that build; volume and power
  still worked. It is an open bug, not a passing build.
- Automatic book preparation was exercised on device and failed on the user's
  card; prepared books need tools/prepare_book.py on a computer. Automatic
  preparation was removed from browser_sort in step 2.

Current device state may differ from historical notes. Before staging a new
build, check the installed About/date, the actual internal root for leftover
NANOV170.IMG files, and the current PLAN.md. Always preserve working device
state and verify files byte-for-byte after any authorized transfer.
