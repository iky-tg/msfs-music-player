# CONTEXT : notes de reprise du projet Music Player (MSFS)

Notes pour le mainteneur (iky_tg) et pour toute future session Claude : tout ce qu'il faut savoir pour reprendre le projet sans relire l'historique.

## Organisation des dossiers (règle à respecter)
- **`~/Projets/msfs-music-player` (Linux) est l'UNIQUE référence** : on modifie le code uniquement ici, puis `git add/commit/push` vers GitHub (`iky-tg/msfs-music-player`).
- **Windows = atelier temporaire** : seulement pour fabriquer l'`.exe` et l'archive de release. On télécharge le zip GitHub à jour, on fabrique, on publie, puis on SUPPRIME ce dossier. On n'y modifie jamais rien.
- Les archives publiées sont conservées sur GitHub (page Releases) : inutile d'en garder des copies ailleurs. `release/` (ignoré par Git) ne sert qu'à fabriquer.
- `Community` / `Community2024` = installations pour jouer, pas le projet.
- **Installation perso (Linux)** : le mod 2.1.0 est dans le stock du MSFS Addon Linker, lié dans le `Community` de MSFS 2020 et de MSFS 2024 (une seule copie, un seul réglage de dossier de musique). L'entrée « Music Player Engine » du menu pointe vers `Community/iky_tg-MusicPlayer/engine_linux/start.sh` (via le lien 2020) : si le lien 2020 est retiré, relancer `bash install.sh` depuis `engine_linux` dans le stock.
- Le projet SDK d'origine (`E:\msfs-musicplayer`) a été supprimé : pour recompiler le `.spb`, recréer un projet SDK dans `sdk/` à partir de `sdk/iky_musicplayer.xml` et `sdk/iky-tg-musicplayer.xml`.

## État du projet
- **Version 2.1.0 publiée** (12/12/2026) sur GitHub Releases (tag `v2.1.0`) et flightsim.to (description en Markdown, champ IA rempli). Testée : MSFS 2020 (Windows, Linux/Proton), MSFS 2024 (Windows ; Linux pour la 2.0).
- Contenu de la 2.1.0 : panneau sans cadre (déplacement par le titre, calé à droite, bouton « masquer », liste 10 lignes avec défilement au survol, clics qui passent sous le lecteur) ; pause automatique (fin de vol lecteur visible, fermeture de MSFS) ; une seule instance du compagnon ; fenêtre Windows Sun Valley et fenêtre Linux GTK3 qui suivent le mode sombre/clair ; icône XApp sous Cinnamon (bouton principal = ouvrir).
- **Bug connu (non corrigé)** : parfois, la musique continue au retour au menu alors que le lecteur était affiché. Explication probable : en fin de vol, MSFS ferme lui-même les panneaux ouverts → `panelInactive` → le panneau envoie `PANEL_HIDDEN` → le moteur suspend la détection de fin de vol. Selon l'ordre des messages, l'un ou l'autre l'emporte. Piste : distinguer une fermeture par l'utilisateur (œil barré / clic sur l'icône) d'une fermeture par MSFS.
- **Oubli à corriger (prochaine version)** : la fenêtre de choix du dossier de musique (bouton « Folder » du panneau, commande `CHOOSE_FOLDER`) est toujours en tkinter (`filedialog.askdirectory`), y compris sous Linux. Elle est lancée dans un sous-processus par `music_engine.py` (`--pick-folder`, fonctions `_pick_folder_and_exit` et `pick_folder_dialog`). Sous Linux, la remplacer par `Gtk.FileChooserDialog` (action SELECT_FOLDER, suit le thème) avec repli sur tkinter si GTK est absent ; sous Windows, garder tkinter (ou appliquer le thème sv-ttk).
- **À faire** : nouvelles captures d'écran pour flightsim.to (lecteur sans cadre, liste, fenêtres du compagnon sombre/clair, fenêtre GTK).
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
12. **Panneau masqué = panneau endormi** : MSFS arrête le JS du panneau quand il est fermé. Le panneau envoie `PANEL_HIDDEN` (événement `panelInactive` + bouton œil barré, qui ferme 900 ms après) ; le moteur suspend alors la détection de fin de vol (`panel_watchdog`). Chaque message du panneau porte son heure de création (`t`, ms) : le moteur ne tient compte que du plus récent pour savoir si le lecteur est masqué (une interrogation `STATE` partie avant le masquage mais arrivée après ne doit pas annuler `PANEL_HIDDEN`), et le panneau cesse d'interroger le moteur dès qu'il se masque (`MP_HIDDEN`). Le curseur de volume est resynchronisé sur l'état du moteur à chaque interrogation. Limite connue et documentée : lecteur masqué en fin de vol → la musique continue jusqu'à la fermeture de MSFS (détection par nom de processus : `FlightSimulator.exe` / `FlightSimulator2024.exe`, via `tasklist` sous Windows et `/proc/*/cmdline` sous Linux).
13. **MSFS 2024 et la position du panneau** : à la réouverture, le panneau revient ailleurs (souvent en miroir). Le JS ne voit pas la position (la vue est placée par MSFS : `left/top = 0`) et ne peut rien y faire. Piste non testée : ancrage `defaultRight` du `.spb`. Documenté dans les README.
14. **Mise à jour** : `music_folder.txt` et le dossier `tracks` par défaut sont DANS le dossier du moteur (donc dans le dossier du mod) : supprimer l'ancien mod les efface. Les README le signalent.

## Licences
- Moteur et scripts : GPL-3.0-or-later (mutagen est GPL) ; panneau et icônes : MIT ; icônes adaptées de Lucide (ISC) et Feather (MIT). Détails : `LICENSE.txt`, `THIRD_PARTY_NOTICES.txt`. Copyright (c) 2026 iky_tg.
- `COPYING.txt` : texte officiel GPL-3.0, présent à la racine.

## MSFS 2024
`Community` et `Community2024` coexistent (depuis la Sim Update 4). MSFS 2024 lit les deux ; `Community2024` est réservé à 2024. Chemin Steam 2024 sous Windows : `%APPDATA%\Microsoft Flight Simulator 2024\Packages\`.

## Fabriquer une release
Voir la section « Build the release » de `README.md`. Tout se fait sous Windows à partir du zip GitHub : `build\build_windows.bat`, `build\make_release_windows.bat`, puis `python build\make_combined_release.py` → `release\combined\iky_tg-MusicPlayer.zip`.

**Checklist à chaque nouvelle version** :
1. numéro de version dans `mod/manifest.json` ET `engine/app_common.py` (`APP_VERSION`) ;
2. `README.md` (page GitHub) : « Current version », « What's new », limitations ;
3. `docs/README.txt` et `docs/README_linux.txt` (consignes de mise à jour si besoin) ;
4. `docs/PRESENTATION.txt` (« What's new ») et description flightsim.to (en Markdown) ;
5. `THIRD_PARTY_NOTICES.txt` si nouvelle bibliothèque ;
6. ce fichier CONTEXT.md ;
7. fabriquer, tester comme un nouvel utilisateur, publier (GitHub Releases + flightsim.to), puis supprimer le dossier de travail Windows.

## Fichiers ajoutés à la main (fait)
- `mod/InGamePanels/musicplayer.spb` : présent.
- `COPYING.txt` : présent à la racine.
- Optionnel, non fait : le projet SDK complet (`PackageSources`) dans `sdk/`.
