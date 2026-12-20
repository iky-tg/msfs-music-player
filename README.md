# Music Player for Microsoft Flight Simulator

Play your own MP3 / OGG / WAV / FLAC files without leaving the simulator.
A toolbar panel inside MSFS shows the playlist and the controls; a small
companion program (the *engine*) plays the music on your computer.

Works on **Windows** and **Linux (Proton)**, with **MSFS 2020** and **MSFS 2024**.

**Current version: 2.1.0** — download it from the **Releases** page.

## What's new in 2.1.0

- Frameless player: no simulator frame; drag it by its title, place it right against the screen edge
- "Hide" button (crossed-out eye); the music keeps playing
- Clicks go through to the cockpit controls around the player
- Track list of 10 lines, one title per line, long titles scroll on hover; clicking a track no longer makes the list jump
- Automatic pause when the flight ends (player visible) and when the simulator is closed
- Only one engine at a time (starting it again brings its window to the front)
- New engine windows following the light / dark mode: Sun Valley theme on Windows, GTK 3 on Linux
  (on Linux Mint: main mouse button on the tray icon opens the window, the other one opens the menu)
- **Updating from 2.0:** delete the old mod folder before installing (on Linux, run `install.sh` again) — see the user README

## Features

- Toolbar panel with its own icon: play/pause, previous, next, shuffle, repeat
  (off / all / one), volume and mute, clickable and draggable progress bar
- Mini player: shrink the player to a small bar (play/pause, previous, next, mute) while the music keeps playing
- Playlist grouped by folder (a chosen folder is scanned recursively, 500 tracks max)
- Title / artist from the file tags (mutagen) or from the file name
- Sleep timer (15 / 30 / 60 min) with remaining time
- "Folder" button to pick another music folder at any time (GTK dialog on Linux, Explorer dialog on Windows)
- Engine with a window and a tray icon (Open / Run-Stop / Quit), status line and log viewer
- 100 % local: the panel talks to the engine on `ws://127.0.0.1:8765`, nothing goes on the Internet
- No music included

## Known limitations

- MSFS 2024: after closing the player and opening it again, it may come back at another place of the screen
- Closing the player with its toolbar icon pauses the music (use the mini player to keep it playing)
- First installation: the simulator window may need to be enlarged once (drag the bottom edge of the player)

## How it works

```
MSFS toolbar panel (HTML/JS)  --WebSocket-->  engine (Python, pygame)  --> your speakers
        mod/                  127.0.0.1:8765         engine/
```

More details in [CONTEXT.md](CONTEXT.md) (in French: architecture, decisions, pitfalls).

## Repository layout

| Folder | Content |
|---|---|
| `mod/` | The MSFS package: `manifest.json`, `layout.json`, panel (`html_ui/`), toolbar icon, compiled panel definition (`InGamePanels/musicplayer.spb`) |
| `engine/` | `music_engine.py` (audio + WebSocket server), `app_common.py` (shared code), `music_player_app.py` (Windows window, tkinter + sv-ttk), `music_player_gtk.py` (Linux window, GTK 3), icons, Windows launcher, Linux `install.sh` / `start.sh` |
| `build/` | Build and packaging scripts (Windows `.bat`, Linux `.sh`, combined release, `make_layout.py`) |
| `docs/` | User READMEs shipped in the package, flightsim.to description |
| `sdk/` | MSFS SDK source files of the panel definition (reference) |

## Install (users)

Download the zip from the **Releases** page and follow the `README.txt` inside
(`README_linux.txt` on Linux).

## Build the release (developers)

Requirements on Windows: Python 3 with `pygame websockets mutagen pystray pillow sv-ttk pyinstaller`.

1. `COPYING.txt` (official GPL-3.0 text) and `mod/InGamePanels/musicplayer.spb` must exist (both are in the repository).
2. After any change in `mod/`, run `python build/make_layout.py` (the release scripts also do it).
3. On Windows, from the repository downloaded from GitHub:
   - `build\build_windows.bat` (the engine `.exe`)
   - `build\make_release_windows.bat` (the Windows package)
   - `python build\make_combined_release.py` -> `release\combined\iky_tg-MusicPlayer.zip`
     (single Windows + Linux package; the Linux part is taken directly from the repository)
4. Publish this zip as a GitHub Release and on flightsim.to.

Never commit `release/`, `dist/` or zip files: publish the zip as a GitHub Release.

## License

- Engine and scripts: GPL-3.0-or-later (see `COPYING.txt`)
- MSFS panel and icons: MIT
- Third-party components and icons: see `THIRD_PARTY_NOTICES.txt`; details in `LICENSE.txt`

Copyright (c) 2026 iky_tg. The code was written with the help of Claude (Anthropic);
concept, design, decisions and testing by iky_tg.
