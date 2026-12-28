<h1 align="center">Echo Nano Audiobooks</h1>

<p align="center">
  Custom firmware for the FiiO Echo Nano with audiobook and meditation playback,
  natural folder sorting, and a faster music library.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/stock%20firmware-V1.7.0%20only-informational.svg?style=flat-square" alt="Stock firmware: V1.7.0 only">
  <img src="https://img.shields.io/badge/status-experimental-orange.svg?style=flat-square" alt="Status: experimental">
</p>

> [!CAUTION]
> Use at your own risk. This is unofficial, experimental firmware. Building or
> flashing it can brick your Echo Nano, lose data, or void the warranty. A
> firmware that does not boot may not be recoverable. The software is provided
> "as is", without warranty of any kind; see [LICENSE](LICENSE). Read
> [Recovery](docs/recovery.md) before flashing.

Echo Nano Audiobooks adds audiobook and meditation support to the FiiO Echo
Nano. The repository contains patches and build tools only, not FiiO firmware.

Tested on Echo Nano hardware 1.0.0 with official firmware V1.7.0 only.

<p align="center">
  <img src="docs/images/main-menu.jpg" width="400" alt="Main menu with Audiobooks selected">
  <img src="docs/images/now-playing-book.jpg" width="400" alt="An audiobook playing">
</p>

## Features

- Audiobooks and Meditations in the main menu, enabled with marker files.
- Book playback in playlist order with saved position, chapters, bookmarks and
  a Continue entry for the last book.
- Previous and Next seek ten seconds while a book plays, including with the
  screen off.
- Playback speed from 1x to 2x for MP3 books, remembered per book.
- Natural folder sorting and sorted folder playback.
- Book and meditation folders stay out of Music Library and Shuffle.
- Faster library refresh, Recent Albums, Artists lists and Shuffle scope from
  NaniteCFW 6.0.5.
- `tools/prepare_book.py` prepares books on a computer and can convert or
  remux M4B files.

## Documentation

| Guide | Contents |
|---|---|
| [User guide](docs/user-guide.md) | Card setup, preparing books, playlists and controls |
| [Development guide](docs/development.md) | Build requirements, architecture, memory and tests |
| [Recovery and device history](docs/recovery.md) | Safety rules, installation recovery and incidents |

## Build and install

1. Download official Echo Nano V1.7.0 firmware `NANOV170.IMG` from
   [FiiO's firmware page](https://forum.fiio.com/note/showNoteContent.do?id=202605161533005115232)
   and save it at the repository root.
2. Install GNU make 4.3 or newer, Python 3.10 or newer, and Arm GNU Toolchain
   14.2.1. On macOS use `gmake`. See the
   [Development guide](docs/development.md#build-and-checks) for full build and
   test details.
3. Build the firmware:

```sh
make check
make audiobook AUDIOBOOK_DATE=YYYYMMDD
```

Use a date newer than the firmware already on the player and not far in the
future. This writes:

- `out/audiobook/NANOV170.IMG`: custom firmware (About shows P4e).
- `out/audiobook/recovery/NANOV170.IMG`: stock recovery image dated one day
  later. Keep it for recovery.

4. Copy `out/audiobook/NANOV170.IMG` to the root of internal storage, not the
   SD card. Safely eject, restart, and check that About shows P4e.
5. Set up your card and prepare books on a computer. See the
   [User guide](docs/user-guide.md).

## Recovery

Read [Recovery and device history](docs/recovery.md) before any device
operation. If the player still boots, copy a recovery image dated later than
the installed build to internal storage and restart. Do not erase flash or
download a loader.

## Known issues

- Now Playing after a reboot opens the last book as plain music. Use
  Audiobooks -> Continue instead.
- The bookmark shortcut can report Bookmark failed even though saving from the
  Bookmarks menu works.
- End-of-book freeze was reported on the 20261125 diagnostic build at the end
  of one long book. The cause is not yet known.
- Speed works only with MP3. Convert other formats for speed control.
- Upstream NaniteCFW: artist list back navigation and shared state have quirks,
  some FLAC `ALBUM ARTIST` tags group by track artist, some unsupported formats
  freeze, and shuffle order resets after a power cycle.

## Credits and license

Built on NaniteCFW 6.0.5 by Marek Pleskac, continuing
pkronstrom/echo-nano-audiobooks. Released under the [MIT License](LICENSE).
Not affiliated with or endorsed by FiiO. FiiO and Echo Nano are trademarks of
their owners.
