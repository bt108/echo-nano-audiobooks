# Echo Nano firmware repo rules

FiiO Echo Nano HW 1.0.0 / stock SW V1.7.0 hard fork. User docs: README.md and
docs/user-guide.md. Build and architecture: docs/development.md. Remaining
tasks: PLAN.md.

## Device safety: read docs/recovery.md first

- Never flash, erase, download a loader, or write to the device unless the
  user explicitly approves that operation. Building an image is not approval.
- Re-identify the USB device and mounted disk on every connection. Disk
  numbers and volume names change.
- NANOV170.IMG is required stock input and is gitignored. Never commit
  firmware, device dumps, private filesystem contents, or built images.
- Long Power (~10 s) is a forced restart, not a guaranteed power-off. A black
  screen does not prove recovery; verify USB enumeration (normal 071b:3203,
  recovery 2207:262d).
- Do not touch the bootloader or memory boundaries. Playback RAM is
  0x03092400..0x0309fff0; 0x0309fff0..0x030a0000 is the preserved reboot flag.
- Preserve working device state. Keep recovery images newer-dated than the
  installed custom image. Never reuse old archived images blindly; check
  docs/recovery.md first.
- Host tests, emulation, and review are not hardware boot safety.

## Repo and build rules

- Read skills/r2-disassembly.md before disassembling stock modules.
- Keep changes small and verified. Cleanup and renames must stay build-neutral
  and produce byte-identical images when possible.
- Toolchain: Arm GNU Toolchain 14.2.1 (GCC 14), GNU make 4.3+, Python 3.10+.
  Build: make audiobook AUDIOBOOK_DATE=YYYYMMDD.
  Full tests: make test AUDIOBOOK_DATE=YYYYMMDD (parallel modules).
  Direct parallel: .venv/bin/python tools/run_tests.py.
  Serial: .venv/bin/python -m unittest discover -s tests -v.
- Static headroom is very small. New code must fit the existing memory bounds
  or free static space first. Never raise the memory limits.
- No GitHub workflows or release packaging. Do not add release scripts.
- Keep docs minimal: README.md for users, docs/user-guide.md for features and
  card setup, docs/development.md for architecture/hooks/memory/tests,
  docs/recovery.md for recovery rules and incident history. Update PLAN.md
  briefly; do not add new status or checkpoint documents.
