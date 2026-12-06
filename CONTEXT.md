# CONTEXT : notes de reprise du projet Music Player (MSFS)

Notes pour le mainteneur (iky_tg) et pour toute future session Claude : tout ce qu'il faut savoir pour reprendre le projet sans relire l'historique.

## État du projet
- Mod fonctionnel et testé : MSFS 2020 (Windows et Linux/Proton) et MSFS 2024 (Linux/Proton, dossier Community ; retest en Community2024 à confirmer).
- Version du paquet : 2.0.0 (`mod/manifest.json`).
- À faire : publier sur flightsim.to (zip unique, `docs/PRESENTATION.txt`, 2 à 3 captures d'écran, crédits mentionnant l'aide de Claude, pas de lien externe dans le texte) et publier le zip dans GitHub Releases.

## Architecture
```
Panneau MSFS (mod/html_ui/...)  --WebSocket JSON-->  moteur Python (engine/music_engine.py)
```
- **Panneau** : `MusicPlayerUI.html/.css/.js`. Le HTML contient `<ingamepanel-custom><ingame-ui panel-id="PANEL_MUSIC_PLAYER">`. Le JS définit une classe qui étend `TemplateElement`, enregistrée avec `customElements.define('ingamepanel-custom', ...)` et appelle `checkAutoload()`.
- **Déclaration du panneau** : `sdk/iky_musicplayer.xml` (`InGamePanels.InGamePanelDefinition id="PANEL_MUSIC_PLAYER" ... icon="ICON_TOOLBAR_MUSIC"`) compilé par le SDK en `mod/InGamePanels/musicplayer.spb`. Le `.spb` ne contient PAS le JS (le JS est chargé depuis `html_ui`).
- **Moteur** : `music_engine.py` (pygame.mixer + serveur `websockets` sur `ws://127.0.0.1:8765`). `music_player_app.py` ajoute la fenêtre tkinter, l'icône de zone de notification (pystray), la ligne d'état, le journal, l'option `--minimized`.

### Protocole WebSocket
Une connexion par commande (one-shot) : le panneau envoie `{"action": "...", "value": ...}` et reçoit l'état.
Actions : `PLAY_PAUSE, NEXT, PREV, SHUFFLE, REPEAT (0/1/2), SLEEP (15/30/60/off), VOLUME, SEEK, PLAYTRACK, SCAN, LIST, STATE, CHOOSE_FOLDER`.
L'état contient notamment `library_version`, `message`, `playlist` (titre, artiste, dossier), `truncated` / `max_tracks`.

### Choix techniques
- Scan récursif du dossier musique, `MAX_TRACKS = 500`, dossier mémorisé dans `music_folder.txt` (à côté du moteur).
- Mutagen (optionnel) lit tags et durées ; sans lui, durée via pygame Sound et titre depuis le nom de fichier.
- SEEK : `play(start=pos)` avec un `seek_offset`.
- Sélecteur de dossier : tkinter lancé dans un processus séparé (`--pick-folder initial outfile`).

## Pièges rencontrés (ne pas refaire)
1. **Mauvais modèle de composant** : `BaseInstrument`/`Gauge` ne fonctionne pas ici ; il faut `ingamepanel-custom` + `TemplateElement`.
2. **`layout.json` périmé** : tailles et dates doivent correspondre aux fichiers. Régénérer avec `python build/make_layout.py` après CHAQUE modification dans `mod/`. Les dates sont au format FILETIME Windows.
3. **Le JS n'est rechargé qu'au redémarrage complet du simulateur.**
4. **Icône de barre d'outils** : MSFS remplit les formes, les traits (stroke) deviennent des blobs. Utiliser uniquement des formes pleines (anneaux en `evenodd`). Voir `mod/html_ui/icons/toolbar/ICON_TOOLBAR_MUSIC.svg`.
5. **pystray sous Linux** : le backend `xorg` n'a pas de menu ; il faut `_appindicator` (paquets `python3-gi` et `gir1.2-ayatanaappindicator3-0.1`, venv créé avec `--system-site-packages`). Ne pas forcer `PYSTRAY_BACKEND`. Clic gauche et droit ouvrent le même menu. Sous GNOME : extension AppIndicator nécessaire.
6. **Pas d'exécutable PyInstaller sous Linux** : on installe via `engine/linux/install.sh` (venv dans `~/.local/share/music-player-engine/venv`, entrée .desktop) et on lance via `start.sh`.
7. **Ne jamais diffuser de musique** : les scripts de release suppriment `music_folder.txt` et `tracks`.
8. Fichier XML du panneau en encodage Windows-1252.

## Licences
- Moteur et scripts : GPL-3.0-or-later (mutagen est GPL) ; panneau et icônes : MIT ; icônes adaptées de Lucide (ISC) et Feather (MIT). Détails : `LICENSE.txt`, `THIRD_PARTY_NOTICES.txt`. Copyright (c) 2026 iky_tg.
- `COPYING.txt` (texte officiel GPL-3.0) n'est pas fourni : `wget -O COPYING.txt https://www.gnu.org/licenses/gpl-3.0.txt`.

## MSFS 2024
`Community` et `Community2024` coexistent (depuis la Sim Update 4). MSFS 2024 lit les deux ; `Community2024` est réservé à 2024. Chemin Steam 2024 sous Windows : `%APPDATA%\Microsoft Flight Simulator 2024\Packages\`.

## Fabriquer une release
Voir la section « Build the release » de `README.md`. Résumé : `build\build_windows.bat` puis `build\make_release_windows.bat` (Windows), `bash build/make_release_linux.sh` (Linux), puis `python build/make_combined_release.py` -> `release/combined/iky_tg-MusicPlayer.zip`.

## Éléments à ajouter à la main dans le dépôt
- `mod/InGamePanels/musicplayer.spb` (copié depuis ton dossier Community ou compilé avec le SDK).
- `COPYING.txt` à la racine.
- Optionnel : le projet SDK complet (`E:\msfs-musicplayer`) dans `sdk/` (le XML de projet et `PackageDefinitions/iky-tg-musicplayer.xml`, plus `PackageSources`).
