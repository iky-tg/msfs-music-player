#!/bin/bash
# Music Player engine - installation sous Linux (Debian, Ubuntu, Linux Mint)
# A lancer une seule fois :  bash install.sh
cd "$(dirname "$0")" || exit 1
APP_DIR="$PWD"
VENV="$HOME/.local/share/music-player-engine/venv"

echo "=== Music Player engine : installation ==="
echo

if command -v apt-get >/dev/null 2>&1; then
    echo "1/3  Installation des paquets du systeme (votre mot de passe sera demande)..."
    sudo apt-get install -y python3-venv python3-pip python3-tk python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 \
        || { echo "ERREUR : l'installation des paquets a echoue."; exit 1; }
    # icone de notification Cinnamon/MATE/Xfce (bouton principal = ouvrir) : facultatif
    sudo apt-get install -y gir1.2-xapp-1.0 >/dev/null 2>&1 || true
else
    echo "1/3  apt n'est pas disponible sur ce systeme."
    echo "     Installez a la main les equivalents de : python3-venv python3-pip python3-tk python3-gi"
    echo "     et de la bibliotheque AppIndicator (voir README_linux.txt), puis relancez ce script."
    read -r -p "     Appuyez sur Entree pour continuer quand meme, ou Ctrl+C pour quitter... " _
fi

echo
echo "2/3  Creation de l'environnement Python et installation des modules..."
mkdir -p "$(dirname "$VENV")"
python3 -m venv --system-site-packages "$VENV" || { echo "ERREUR : creation de l'environnement impossible."; exit 1; }
"$VENV/bin/pip" install --quiet pygame websockets mutagen pystray pillow \
    || { echo "ERREUR : installation des modules Python impossible."; exit 1; }

echo
echo "3/3  Creation de l'entree dans le menu des applications..."
chmod +x "$APP_DIR/start.sh"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/music-player-engine.desktop" << DESKTOP
[Desktop Entry]
Type=Application
Name=Music Player Engine
Comment=Music engine for the Music Player mod of Microsoft Flight Simulator
Exec=bash "$APP_DIR/start.sh"
Icon=$APP_DIR/MusicPlayer.png
Terminal=false
Categories=AudioVideo;Audio;
DESKTOP

echo
echo "Installation terminee."
echo "Lancez le moteur depuis le menu des applications (Music Player Engine)"
echo "ou avec :  bash \"$APP_DIR/start.sh\""
