#!/bin/bash
# Music Player - assemble the Linux package
# Usage:  bash build/make_release_linux.sh
ROOT="$(cd "$(dirname "$0")/.." && pwd)" || exit 1
cd "$ROOT" || exit 1
MOD="$ROOT/mod"

echo "=== Music Player : assemble the Linux package ==="
echo

if [ ! -f "$MOD/InGamePanels/musicplayer.spb" ]; then
    echo "mod/InGamePanels/musicplayer.spb is missing: copy it from your Community folder or build it with the SDK."
    exit 1
fi

for f in engine/music_engine.py engine/music_player_app.py engine/music_player_gtk.py engine/app_common.py engine/MusicPlayer.png \
         engine/linux/install.sh engine/linux/start.sh docs/README_linux.txt THIRD_PARTY_NOTICES.txt LICENSE.txt COPYING.txt; do
    if [ ! -f "$f" ]; then
        echo "Missing file: $f"
        if [ "$f" = "COPYING.txt" ]; then
            echo "Download it:  wget -O COPYING.txt https://www.gnu.org/licenses/gpl-3.0.txt"
        fi
        exit 1
    fi
done

python3 build/make_layout.py >/dev/null 2>&1

OUT="$ROOT/release/linux/iky_tg-MusicPlayer"
rm -rf "$ROOT/release/linux"
mkdir -p "$OUT/engine_linux"
cp "$MOD/manifest.json" "$MOD/layout.json" "$OUT/"
cp -r "$MOD/html_ui" "$MOD/InGamePanels" "$OUT/"
rm -f "$OUT/InGamePanels/.gitkeep"
cp engine/music_engine.py engine/music_player_app.py engine/music_player_gtk.py engine/app_common.py engine/MusicPlayer.png engine/linux/install.sh engine/linux/start.sh "$OUT/engine_linux/"
cp docs/README_linux.txt "$OUT/README.txt"
cp THIRD_PARTY_NOTICES.txt LICENSE.txt COPYING.txt "$OUT/"
chmod +x "$OUT/engine_linux/install.sh" "$OUT/engine_linux/start.sh"
tar -czf "$ROOT/release/iky_tg-MusicPlayer_Linux.tar.gz" -C "$ROOT/release/linux" iky_tg-MusicPlayer

echo
echo "DONE."
echo "Folder : $OUT"
echo "Archive: $ROOT/release/iky_tg-MusicPlayer_Linux.tar.gz"
