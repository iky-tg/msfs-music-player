#!/bin/bash
# Music Player engine - lancement sous Linux
cd "$(dirname "$0")" || exit 1
VENV="$HOME/.local/share/music-player-engine/venv"
if [ ! -x "$VENV/bin/python" ]; then
    MSG="Music Player engine is not installed yet. Run:  bash install.sh   (in $PWD)"
    echo "$MSG"
    command -v notify-send >/dev/null 2>&1 && notify-send "Music Player Engine" "$MSG"
    exit 1
fi
exec "$VENV/bin/python" music_player_app.py "$@"
