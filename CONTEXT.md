# CONTEXT : notes de reprise du projet Music Player (MSFS)

Notes pour le mainteneur (iky_tg) et pour toute future session Claude : tout ce qu'il faut savoir pour reprendre le projet sans relire l'historique.

## État du projet
- Version 2.0.0 publiée (flightsim.to + GitHub Releases), zip dans `release/iky_tg-MusicPlayer.zip`.
- **Version 2.1.0 en cours** (pas encore publiée). Fait et testé :
  - compagnon : une seule instance à la fois (testé Linux) ;
  - compagnon Linux en GTK3 (`engine/music_player_gtk.py`) : thème du bureau, mode sombre/clair, ligne de crédit, icône XApp (bouton principal = ouvrir, autre bouton = menu) ;
  - panneau MSFS 2020 : sans cadre, déplacement par le titre, bouton « masquer » (œil barré), calé à droite, liste 10 lignes (1 titre par ligne, défilement au survol), clics qui passent sous le lecteur.
  - pause automatique : fin de vol avec lecteur visible (panneau silencieux 8 s), fermeture de MSFS 2020/2024 (vérifiée toutes les 5 s) ; lecteur masqué = musique continue (testé Linux/MSFS 2020).
  - fenêtre Windows (`music_player_app.py`) : thème Sun Valley (`sv-ttk`), suit le mode sombre/clair de Windows (registre + barre de titre DWM), crédit ; testée et exe fabriqué sous Windows ;
  - panneau testé dans MSFS 2024 (Windows) : OK, sauf position non retenue (voir piège 13).
- Version `2.1.0` dans `mod/manifest.json` ; README (Windows/Linux) avec section « UPDATING FROM AN OLDER VERSION » ; PRESENTATION.txt avec « WHAT'S NEW IN 2.1.0 » ; THIRD_PARTY_NOTICES complété (sv-ttk, PyGObject/GTK/XApp).
- **Reste à faire** : fabriquer la release 2.1.0, entièrement sous Windows à partir du zip GitHub : `build\build_windows.bat`, `build\make_release_windows.bat`, puis `python build\make_combined_release.py` (la partie Linux est prise directement dans le dépôt si l'archive `_Linux.tar.gz` est absente), tester comme un nouvel utilisateur, publier (flightsim.to + GitHub Releases).
- **Idées pour la suite** : application EFB pour MSFS 2024 (SDK 2024, JS/JSX) ; essai d'ancrage `defaultLeft` au lieu de `defaultRight` dans `sdk/iky_musicplayer.xml` (recompiler le `.spb`).

## Architecture
```
Panneau MSFS (mod/html_ui/...)  --WebSocket JSON-->  moteur Python (engine/music_engine.py)
```
- **Panneau** : `MusicPlayerUI.html/.css/.js`. Le HTML contient `<ingamepanel-custom><ingame-ui panel-id="PANEL_MUSIC_PLAYER">`. Le JS définit une classe qui étend `TemplateElement`, enregistrée avec `customElements.define('ingamepanel-custom', ...)` et appelle `checkAutoload()`.
- **Déclaration du panneau** : `sdk/iky_musicplayer.xml` (`InGamePanels.InGamePanelDefinition id="PANEL_MUSIC_PLAYER" ... icon="ICON_TOOLBAR_MUSIC"`) compilé par le SDK en `mod/InGamePanels/musicplayer.spb`. Le `.spb` ne contient PAS le JS (le JS est chargé depuis `html_ui`).
- **Moteur** : `music_engine.py` (pygame.mixer + serveur `websockets` sur `ws://127.0.0.1:8765`).
- **Fenêtres du compagnon (DEUX fichiers, penser à modifier les deux)** : `music_player_app.py` (tkinter + pystray, Windows ; aussi secours Linux si GTK absent) et `music_player_gtk.py` (GTK3, Linux, lancé par `start.sh`). Le commun est dans `app_common.py` : version, crédit, icône, verrou une seule instance (port local 8764), textes d'état.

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
9. **Panneau sans cadre (MSFS 2020)** : `panelInvisible` rend TOUT le panneau invisible (ce n'est pas un mode sans cadre). On utilise notre propre classe `mp-frameless` (CSS) : fond transparent, `pointer-events: none` sur la fenêtre et `auto` sur le lecteur (les clics passent dessous), barre de titre MSFS invisible placée sur le titre du lecteur (`placeDragHandle`) pour le déplacer, boutons de la barre MSFS masqués. Fermeture via `panel.closePanel()` (bouton œil barré).
10. **Taille de la fenêtre du panneau** : décidée et mémorisée par MSFS. `UPDATE_PANEL_HEIGHT` et `UPDATE_PANEL_RECT` envoyés depuis le JS sont ignorés ; changer `resize` en JS inverse les sens. Le lecteur a donc sa propre taille (calé en haut à droite, liste max 272px = dossier + 10 lignes, rétrécit si la fenêtre est trop basse). À la 1re installation, l'utilisateur peut devoir agrandir une fois la fenêtre, ou masquer/réafficher le lecteur s'il apparaît grand en haut à gauche.
11. La police de MSFS n'a pas le caractère « … » : `text-overflow: clip`, pas `ellipsis`.
12. **Panneau masqué = panneau endormi** : MSFS arrête le JS du panneau quand il est fermé. Le panneau envoie `PANEL_HIDDEN` (événement `panelInactive` + bouton œil barré, qui ferme 900 ms après) ; le moteur suspend alors la détection de fin de vol (`panel_watchdog`). Limite connue et documentée : lecteur masqué en fin de vol → la musique continue jusqu'à la fermeture de MSFS (détection par nom de processus : `FlightSimulator.exe` / `FlightSimulator2024.exe`, via `tasklist` sous Windows et `/proc/*/cmdline` sous Linux).
13. **MSFS 2024 et la position du panneau** : à la réouverture, le panneau revient ailleurs (souvent en miroir). Le JS ne voit pas la position (la vue est placée par MSFS : `left/top = 0`) et ne peut rien y faire. Piste non testée : ancrage `defaultRight` du `.spb`. Documenté dans les README.
14. **Mise à jour** : `music_folder.txt` et le dossier `tracks` par défaut sont DANS le dossier du moteur (donc dans le dossier du mod) : supprimer l'ancien mod les efface. Les README le signalent.

## Licences
- Moteur et scripts : GPL-3.0-or-later (mutagen est GPL) ; panneau et icônes : MIT ; icônes adaptées de Lucide (ISC) et Feather (MIT). Détails : `LICENSE.txt`, `THIRD_PARTY_NOTICES.txt`. Copyright (c) 2026 iky_tg.
- `COPYING.txt` : texte officiel GPL-3.0, présent à la racine.

## MSFS 2024
`Community` et `Community2024` coexistent (depuis la Sim Update 4). MSFS 2024 lit les deux ; `Community2024` est réservé à 2024. Chemin Steam 2024 sous Windows : `%APPDATA%\Microsoft Flight Simulator 2024\Packages\`.

## Fabriquer une release
Voir la section « Build the release » de `README.md`. Résumé : `build\build_windows.bat` puis `build\make_release_windows.bat` (Windows), `bash build/make_release_linux.sh` (Linux), puis `python build/make_combined_release.py`.
Le script combiné crée le zip dans `release/combined/` ; le zip final de la version publiée est rangé dans `release/iky_tg-MusicPlayer.zip`.

## Fichiers ajoutés à la main (fait)
- `mod/InGamePanels/musicplayer.spb` : présent.
- `COPYING.txt` : présent à la racine.
- Optionnel, non fait : le projet SDK complet (`PackageSources`) dans `sdk/`.
