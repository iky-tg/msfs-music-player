MUSIC PLAYER for Microsoft Flight Simulator 2020 - Linux version
=========================================================================

Play your own music (MP3, OGG, WAV, FLAC) from a toolbar panel in the simulator.
No music is included: you use your own files.

The simulator runs through Proton (Steam Play). The panel talks to a small
"engine" program running on your Linux desktop, which plays the music.


INSTALLATION
------------
1. Copy the folder "iky_tg-MusicPlayer" into the Community folder of the simulator.
   With the Steam version this is usually:
   ~/.local/share/Steam/steamapps/compatdata/1250410/pfx/drive_c/users/steamuser/AppData/Roaming/Microsoft Flight Simulator/Packages/Community
   (Flatpak Steam: ~/.var/app/com.valvesoftware.Steam/.local/share/Steam/... with the same end of path)

2. Install the engine ONCE. Open a terminal in the folder "engine_linux" (inside
   the mod folder) and run:

       bash install.sh

   On Debian, Ubuntu and Linux Mint it does everything for you (your password is
   asked once): system packages, a private Python environment in
   ~/.local/share/music-player-engine, and an entry "Music Player Engine" in
   your applications menu.

3. Start "Music Player Engine" from the applications menu (or run
   "bash start.sh" in the folder "engine_linux"). A small window opens and an
   icon appears in the notification area of your panel.

4. Start the simulator, open the toolbar and click the music note icon.
   When the panel shows "WS OK" in green, everything is connected.
   "WS KO" in red means the engine is not running.


UPDATING FROM AN OLDER VERSION (2.0.x or 2.1.x)
-----------------------------------------------
Do not copy the new files over the old ones: install the new version cleanly.
1. Quit the old engine: notification-area icon, then "Quit".
2. If you put your music in the "tracks" folder inside the old mod folder, move
   it somewhere else first (for example to ~/Music).
3. Delete the old folder "iky_tg-MusicPlayer" from Community (and from
   Community2024 if you also put it there).
4. Copy the new folder. Coming from 2.0.x only: run "bash install.sh" AGAIN in
   "engine_linux" (version 2.1 and later need a few more system packages for
   the GTK 3 window, and the entry of the applications menu is updated).
   Coming from 2.1.x, this is not needed.
5. Choose your music folder again with the "Folder" button of the panel.

Other distributions: install.sh needs apt. Install the equivalents by hand,
then run install.sh and press Enter when it asks (these names are given as a
guide and are untested):
   Fedora : sudo dnf install python3-tkinter python3-gobject gtk3 libayatana-appindicator-gtk3
   Arch   : sudo pacman -S tk python-gobject gtk3 libayatana-appindicator


THE ENGINE WINDOW AND ICON
--------------------------
The window shows:
- a status line: "Engine running" (green) or "Engine stopped";
- whether the simulator panel is connected;
- the current music folder and the number of tracks;
- a "Show logs" button that displays the engine messages (useful if something fails).

The window uses your desktop theme and follows its light or dark mode. Only one
engine can run at a time: starting it again simply brings its window to the front.

Closing the window does NOT stop the music: the engine keeps running in the
notification area. On Linux Mint (Cinnamon), MATE and XFCE, the main mouse
button on the icon opens the window and the other button opens the menu. On
other desktops, a click on the icon opens the menu:
- Open ............... show the window again
- Stop / Run engine .. stop the music and the connection, or start them again
- Quit ............... close the engine completely

Desktops based on GNOME do not show notification icons by default: install the
extension "AppIndicator and KStatusNotifierItem Support". Linux Mint (Cinnamon),
KDE Plasma and XFCE work out of the box.


CHOOSING YOUR MUSIC
-------------------
- Click the folder icon in the panel and pick your music folder. Sub-folders are
  included automatically, and each folder gets its own heading in the list.
- Or open engine_linux/music_folder.txt, write the path on one line, save, then
  click the SCAN button (circular arrows) in the panel.
- Title and artist are read from the file tags, or from the file name when it is
  written as "Artist - Title.mp3". A leading track number ("01 - ") is ignored.
- LIMIT: 500 tracks. Please do not use huge libraries (thousands of files):
  loading would be slow and the extra tracks are ignored.


CONTROLS
--------
Play / pause, previous, next ..... centre buttons
Shuffle and repeat ............... repeat has three states: off, all tracks, one track (1)
Progress bar ..................... click or drag to move inside the track
Volume ........................... slider; click the speaker icon to mute / unmute
List / lyrics .................... buttons at the top right of the panel
Mini player (arrows, top right) .. shrinks the player to a small bar: move grip,
                                   music note (back to the full player), previous,
                                   play / pause, next, mute. The music keeps playing.
Toolbar icon ..................... opens / closes the player. Closing it pauses
                                   the music (use the mini player to keep it playing)
Move the player .................. drag its title "MUSIC PLAYER"
Sleep timer (moon) ............... each click: 15 min, 30 min, 60 min, off
Scan (circular arrows) ........... re-read the music folder
Folder icon ...................... choose another music folder


TROUBLESHOOTING
---------------
- Microsoft Flight Simulator 2024: when you close the player and open it again,
  it may come back at another place (often the opposite side of the screen).
  Just drag it back by its title. This does not happen in MSFS 2020.
- First installation or new version: the player may appear large, at the top
  left of the screen. Close it with its toolbar icon and open it again:
  it gets its normal size back.
- The track list shows fewer than 10 tracks or the player looks cut at the
  bottom: the simulator window is too small. Drag the bottom edge of the
  player down once; the simulator remembers the size.
- "WS KO" in the panel: the engine is not running, or it was stopped from its
  icon. Start "Music Player Engine" again, or choose "Run engine" in the icon menu.
- The music pauses by itself when you close the player with its toolbar icon,
  when the flight ends (crash, back to the menu) and when the simulator is
  closed. In MSFS 2024 the pause is immediate; in MSFS 2020 it comes after
  about 8 seconds (the simulator puts the closed player to sleep). To keep the
  music playing, shrink the player to the mini player instead of closing it.
- Starting the engine a second time only brings its window to the front:
  only one copy can run at a time.
- "Engine error: port 8765 is not available": another copy of the engine is
  already running. Quit it from its icon.
- "Music Player engine is not installed yet": run "bash install.sh" once.
- No sound: check your sound settings and the panel volume slider.
- No icon in the notification area: see the note about GNOME above. The window
  can still be opened with "bash start.sh".
- The engine only talks to the simulator on your own computer (127.0.0.1,
  port 8765). Nothing is sent over the Internet.


UNINSTALL
---------
Quit the engine from its icon, then delete the folder "iky_tg-MusicPlayer" from
Community, and run:
   rm -rf ~/.local/share/music-player-engine ~/.local/share/applications/music-player-engine.desktop

CREDITS AND LICENSES
--------------------
This mod uses open-source components (pygame, websockets, mutagen, pystray, Pillow).
Their licenses are listed in THIRD_PARTY_NOTICES.txt. The source code of the engine
is included in this package.
The license of this mod itself is in LICENSE.txt (engine: GPL-3.0-or-later;
simulator panel and icons: MIT).
