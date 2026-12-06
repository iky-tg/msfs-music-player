# Music Player for Microsoft Flight Simulator

Play your own MP3 / OGG / WAV / FLAC files without leaving the simulator.
A toolbar panel inside MSFS shows the playlist and the controls; a small
companion program (the *engine*) plays the music on your computer.

Works on **Windows** and **Linux (Proton)**, with **MSFS 2020** and **MSFS 2024**.

## Features

- Toolbar panel with its own icon: play/pause, previous, next, shuffle, repeat
  (off / all / one), volume, clickable and draggable progress bar
- Playlist grouped by folder (a chosen folder is scanned recursively, 500 tracks max)
- Title / artist from the file tags (mutagen) or from the file name
- Sleep timer (15 / 30 / 60 min) with remaining time
- "Folder" button to pick another music folder at any time
- Engine with a window and a tray icon (Open / Run-Stop / Quit), status line and log viewer
- 100 % local: the panel talks to the engine on `ws://127.0.0.1:8765`, nothing goes on the Internet
- No music included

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
| `engine/` | `music_engine.py` (audio + WebSocket server), `music_player_app.py` (window + tray), icons, Windows launcher, Linux `install.sh` / `start.sh` |
| `build/` | Build and packaging scripts (Windows `.bat`, Linux `.sh`, combined release, `make_layout.py`) |
| `docs/` | User READMEs shipped in the package, flightsim.to description |
| `sdk/` | MSFS SDK project files (reference) |

## Install (users)

Download the zip from the **Releases** page and follow the `README.txt` inside
(`README_linux.txt` on Linux).

## Build the release (developers)

Requirements: Python 3, `pygame websockets mutagen pystray pillow` (+ `pyinstaller` on Windows).

1. Put `COPYING.txt` (official GPL-3.0 text) at the root:
   `wget -O COPYING.txt https://www.gnu.org/licenses/gpl-3.0.txt`
2. Make sure `mod/InGamePanels/musicplayer.spb` exists (compiled with the MSFS SDK from `sdk/`).
3. After any change in `mod/`, run `python build/make_layout.py` (the release scripts also do it).
4. **Windows:** `build\build_windows.bat`, then `build\make_release_windows.bat`
5. **Linux:** `bash build/make_release_linux.sh`, copy `release/iky_tg-MusicPlayer_Linux.tar.gz`
   into the `release/` folder of the Windows machine
6. `python build/make_combined_release.py` -> `release/combined/iky_tg-MusicPlayer.zip`
   (the single package for flightsim.to / GitHub Releases)

Never commit `release/`, `dist/` or zip files: publish the zip as a GitHub Release.

## License

- Engine and scripts: GPL-3.0-or-later (see `COPYING.txt`)
- MSFS panel and icons: MIT
- Third-party components and icons: see `THIRD_PARTY_NOTICES.txt`; details in `LICENSE.txt`

Copyright (c) 2026 iky_tg. The code was written with the help of Claude (Anthropic).
