MUSIC PLAYER for Microsoft Flight Simulator 2020
=========================================================

Play your own music (MP3, OGG, WAV, FLAC) from a toolbar panel in the simulator.
No music is included: you use your own files.


INSTALLATION (Windows)
----------------------
1. Copy the folder "iky_tg-MusicPlayer" into your Community folder.
2. Double-click "Start Music Player.bat" (inside the mod folder).
   A small window opens and an icon appears in the notification area near the
   clock (it may be hidden behind the small "^" arrow).
3. In the simulator, open the toolbar and click the music note icon.

When the panel shows "WS OK" in green, everything is connected.
"WS KO" in red means the engine is not running: start it again with the .bat file.
You can start the engine before or after the simulator.


UPDATING FROM AN OLDER VERSION (2.0.x or 2.1.x)
-----------------------------------------------
Do not copy the new files over the old ones: install the new version cleanly.
1. Quit the old engine: right-click its icon near the clock, then "Quit".
2. If you put your music in the "tracks" folder inside the old mod folder, move
   it somewhere else first (for example to your Music folder).
3. Delete the old folder "iky_tg-MusicPlayer" from Community (and from
   Community2024 if you also put it there).
4. Install the new version as described above.
5. If you copied the engine (the "engine" folder or MusicPlayerEngine.exe) or a
   shortcut to it somewhere else, delete that old copy and use the new one.
6. Choose your music folder again with the "Folder" button of the panel.


THE ENGINE WINDOW AND ICON
--------------------------
The engine is the small program that plays the music. It shows:
- a status line: "Engine running" (green) or "Engine stopped";
- whether the simulator panel is connected;
- the current music folder and the number of tracks;
- a "Show logs" button that displays the engine messages (useful if something fails).

The window follows the light or dark mode of Windows. Only one engine can run
at a time: starting it again simply brings its window to the front.

Closing the window does NOT stop the music: the engine keeps running in the
notification area. Click its icon to open the window, or right-click it:
- Open ........ show the window again
- Stop / Run engine ... stop the music and the connection, or start them again
- Quit ........ close the engine completely

To start the engine hidden in the notification area, create a shortcut to
engine\MusicPlayerEngine.exe and add  --minimized  at the end of its target.


CHOOSING YOUR MUSIC
-------------------
- Click the folder icon in the panel and pick your music folder. Sub-folders are
  included automatically, and each folder gets its own heading in the list.
- Or open engine\music_folder.txt, write the path on one line, save, then click
  the SCAN button (circular arrows) in the panel.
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
  icon. Start "Start Music Player.bat", or right-click the icon and choose "Run engine".
- The music pauses by itself when you close the player with its toolbar icon,
  when the flight ends (crash, back to the menu) and when the simulator is
  closed. In MSFS 2024 the pause is immediate; in MSFS 2020 it comes after
  about 8 seconds (the simulator puts the closed player to sleep). To keep the
  music playing, shrink the player to the mini player instead of closing it.
- Starting the engine a second time only brings its window to the front:
  only one copy can run at a time.
- "Engine error: port 8765 is not available": another copy of the engine is
  already running. Look for its icon in the notification area and quit it.
- No sound: check the Windows volume mixer and the panel volume slider.
- Windows shows "Windows protected your PC" the first time: click "More info",
  then "Run anyway". The engine is an unsigned program built with PyInstaller.
  Some antivirus tools may also warn about it: this is a known false positive
  for this kind of program.
- The folder window does not appear (simulator in full screen): press Alt+Tab,
  or use windowed / borderless mode while choosing the folder.
- The engine only talks to the simulator on your own computer (127.0.0.1,
  port 8765). Nothing is sent over the Internet.


UNINSTALL
---------
Right-click the engine icon and choose Quit, then delete the folder
"iky_tg-MusicPlayer" from Community.

CREDITS AND LICENSES
--------------------
This mod uses open-source components (pygame, websockets, mutagen, pystray, Pillow).
Their licenses are listed in THIRD_PARTY_NOTICES.txt. The source code of the engine
is included in this package.
The license of this mod itself is in LICENSE.txt (engine: GPL-3.0-or-later;
simulator panel and icons: MIT).
