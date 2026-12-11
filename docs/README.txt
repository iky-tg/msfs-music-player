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


THE ENGINE WINDOW AND ICON
--------------------------
The engine is the small program that plays the music. It shows:
- a status line: "Engine running" (green) or "Engine stopped";
- whether the simulator panel is connected;
- the current music folder and the number of tracks;
- a "Show logs" button that displays the engine messages (useful if something fails).

Closing the window does NOT stop the music: the engine keeps running in the
notification area. Right-click its icon:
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
Volume ........................... slider with the speaker icon
List / lyrics .................... buttons at the top right of the panel
Eye (crossed out) ................ hide the player (open it again with its
                                   toolbar icon; the music keeps playing)
Move the player .................. drag its title "MUSIC PLAYER"
Sleep timer (moon) ............... each click: 15 min, 30 min, 60 min, off
Scan (circular arrows) ........... re-read the music folder
Folder icon ...................... choose another music folder


TROUBLESHOOTING
---------------
- First installation or new version: the player may appear large, at the top
  left of the screen. Hide it (crossed-out eye) and open it again from the
  toolbar: it gets its normal size back.
- The track list shows fewer than 10 tracks or the player looks cut at the
  bottom: the simulator window is too small. Drag the bottom edge of the
  player down once; the simulator remembers the size.
- "WS KO" in the panel: the engine is not running, or it was stopped from its
  icon. Start "Start Music Player.bat", or right-click the icon and choose "Run engine".
- The music pauses by itself when the flight ends (crash, back to the menu)
  or when the simulator is closed. Exception: if the player is hidden when the
  flight ends, the music keeps playing until you close the simulator.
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
