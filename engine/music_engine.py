#!/usr/bin/env python3
# Copyright (C) 2026 iky_tg
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
# Music Player - moteur audio (Windows et Linux)
# Lit les pistes du dossier "tracks" a cote de ce fichier et repond au panneau MSFS
# via un serveur WebSocket local (ws://127.0.0.1:8765).
import os
import sys


def _pick_folder_and_exit():
    """Mode special : ouvre la fenetre de choix de dossier et ecrit le resultat dans un fichier."""
    i = sys.argv.index("--pick-folder")
    initial = sys.argv[i + 1] if len(sys.argv) > i + 1 else ""
    outfile = sys.argv[i + 2] if len(sys.argv) > i + 2 else ""

    def answer(text):
        if outfile:
            with open(outfile, "w", encoding="utf-8") as f:
                f.write(text)
        else:
            try:
                sys.stdout.write(text)
            except Exception:
                pass

    path = None
    # Linux : selecteur de dossier GTK (suit le theme du bureau et le mode sombre / clair,
    # comme la fenetre du compagnon) ; repli sur tkinter si GTK n'est pas disponible
    if sys.platform.startswith("linux"):
        try:
            path = _pick_folder_gtk(initial)
        except Exception:
            path = None
    if path is None:
        try:
            path = _pick_folder_tk(initial)
        except Exception as e:
            answer("ERR:" + str(e))
            sys.exit(1)
    answer("OK:" + (path or ""))
    sys.exit(0)


def _pick_folder_gtk(initial):
    """Selecteur GTK 3. Renvoie le chemin choisi, "" si annule."""
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    if not Gtk.init_check(None)[0]:
        raise RuntimeError("GTK unavailable")
    _gtk_follow_dark_mode(Gtk)
    dlg = Gtk.FileChooserDialog(title="Choose your music folder",
                                action=Gtk.FileChooserAction.SELECT_FOLDER)
    dlg.add_buttons("_Cancel", Gtk.ResponseType.CANCEL, "_Select", Gtk.ResponseType.OK)
    dlg.set_default_response(Gtk.ResponseType.OK)
    dlg.set_keep_above(True)
    dlg.set_position(Gtk.WindowPosition.CENTER)
    if initial and os.path.isdir(initial):
        dlg.set_current_folder(initial)
    dlg.present()
    resp = dlg.run()
    path = dlg.get_filename() if resp == Gtk.ResponseType.OK else ""
    dlg.destroy()
    while Gtk.events_pending():
        Gtk.main_iteration()
    return path or ""


def _gtk_follow_dark_mode(Gtk):
    """Lit la preference sombre / clair du systeme (portail XDG), comme music_player_gtk.py."""
    try:
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        res = bus.call_sync("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
                            "org.freedesktop.portal.Settings", "Read",
                            GLib.Variant("(ss)", ("org.freedesktop.appearance", "color-scheme")),
                            None, Gio.DBusCallFlags.NONE, 1000, None)
        value = res.unpack()[0]
        while isinstance(value, (tuple, list)) and value:
            value = value[0]
        if isinstance(value, int) and value in (1, 2):   # 1 = sombre, 2 = clair
            Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", value == 1)
    except Exception:
        pass


def _pick_folder_tk(initial):
    """Selecteur tkinter. Sous Windows, c'est la fenetre native de l'Explorateur (elle suit
    le mode sombre / clair de Windows) : on la rend nette sur les ecrans mis a l'echelle."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    root.withdraw()
    try:
        root.attributes("-topmost", True)
    except Exception:
        pass
    path = filedialog.askdirectory(parent=root, title="Choose your music folder",
                                   initialdir=initial or None, mustexist=True)
    root.destroy()
    return path or ""


if "--pick-folder" in sys.argv:
    _pick_folder_and_exit()

import json, os, re, time, threading, asyncio, random, subprocess, collections
import pygame
import websockets

# Journal des messages du moteur (affiche dans la fenetre, et dans la console si elle existe)
LOG_LINES = collections.deque(maxlen=1000)
_log_seq = 0


def log(msg):
    global _log_seq
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    _log_seq += 1
    LOG_LINES.append((_log_seq, line))
    try:
        print(line)
    except Exception:
        pass


def get_logs(since=0):
    """Lignes de journal plus recentes que le numero 'since' : liste de (numero, texte)."""
    return [(n, t) for (n, t) in list(LOG_LINES) if n > since]


# mutagen est facultatif : il permet de lire les tags (titre, artiste) et la duree.
# Sans lui, le titre et l'artiste sont deduits du nom du fichier ("Artiste - Titre.mp3").
try:
    from mutagen import File as MutagenFile
except Exception:
    MutagenFile = None

# Dossier du programme (a cote duquel se trouvent "tracks" et "music_folder.txt")
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TRACKS_DIR = os.path.join(BASE_DIR, "tracks")
CONFIG_FILE = os.path.join(BASE_DIR, "music_folder.txt")
CONFIG_TEMPLATE = """# Indiquez ici le dossier qui contient vos musiques (une seule ligne, sans guillemets).
# Les sous-dossiers sont lus aussi : toutes les pistes sont ajoutees a la liste.
# Exemple Windows : D:\\Musique
# Exemple Linux   : /home/votre_nom/Musique
# Laissez vide pour utiliser le dossier "tracks" a cote de ce programme.
# Apres modification, appuyez sur le bouton SCAN du lecteur (ou relancez le moteur).

"""
PORT = 8765
AUDIO_EXT = (".mp3", ".ogg", ".wav", ".flac")
MAX_TRACKS = 500   # nombre maximum de pistes chargees (au-dela, les suivantes sont ignorees)

state = {"is_playing": False, "is_paused": False, "current_track": 0, "track_count": 0,
         "track_name": "", "track_artist": "", "track_timer": 0.0, "track_duration": 0.0,
         "volume": 0.8, "muted": False, "shuffle": 0, "repeat": 0, "sleep_timer": 0,
         "message": "", "library_version": 0}
tracks = []        # noms de fichiers
track_meta = []    # [{"title", "artist", "duration"}] dans le meme ordre que tracks
music_dir = DEFAULT_TRACKS_DIR
library_lock = threading.RLock()   # evite de lire la liste pendant qu'elle est reconstruite
choosing_folder = False
message_until = 0.0
last_client_time = 0.0   # derniere fois qu'un panneau a parle au moteur
PANEL_TIMEOUT = 8.0      # sans nouvelles du panneau pendant ce temps : vol termine ou simulateur ferme
panel_msg_t = 0          # heure (cote panneau, en ms) du message le plus recent recu du panneau
last_sim_check = 0.0
SIM_EXE_NAMES = ("flightsimulator.exe", "flightsimulator2024.exe")
library_truncated = False
current_index = 0
seek_offset = 0.0  # position de depart apres un deplacement dans la piste (secondes)
SLEEP_MINUTES = [0, 15, 30, 60]   # minuteur d'arret : 0 = desactive
sleep_index = 0
sleep_deadline = 0.0              # heure d'arret (time.monotonic), 0 = pas de minuteur


def read_meta(filename):
    """Titre, artiste et duree d'une piste : tags si possible, sinon nom du fichier."""
    path = os.path.join(music_dir, filename)
    name = os.path.basename(filename)
    base = os.path.splitext(name)[0]
    # On retire un numero de piste en debut de nom ("01 - ", "02. ", "3_" ...)
    base = re.sub(r"^\s*\d{1,3}\s*[-._)]\s*", "", base) or os.path.splitext(name)[0]
    if " - " in base:
        artist, title = base.split(" - ", 1)
    else:
        artist, title = "", base
    duration = 0.0
    if MutagenFile is not None:
        try:
            f = MutagenFile(path, easy=True)
            if f is not None:
                if f.info is not None and getattr(f.info, "length", None):
                    duration = float(f.info.length)
                if f.tags:
                    t = f.tags.get("title")
                    a = f.tags.get("artist")
                    if t and str(t[0]).strip():
                        title = str(t[0]).strip()
                    if a and str(a[0]).strip():
                        artist = str(a[0]).strip()
        except Exception:
            pass
    return {"title": title.strip(), "artist": artist.strip(), "duration": duration}


def read_config_text():
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(CONFIG_FILE, encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
        except Exception:
            break
    return ""


def save_music_folder(path):
    """Ecrit le dossier choisi dans music_folder.txt (les lignes de commentaire sont conservees)."""
    text = read_config_text() if os.path.exists(CONFIG_FILE) else CONFIG_TEMPLATE
    out, done = [], False
    for line in text.splitlines():
        st = line.strip()
        if st and not st.startswith("#"):
            if not done:
                out.append(path)
                done = True
            continue
        out.append(line)
    if not done:
        out.append(path)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def read_config_line():
    """Premiere ligne utile de music_folder.txt (le fichier est cree s'il n'existe pas)."""
    if not os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(CONFIG_TEMPLATE)
        except Exception:
            pass
    text = read_config_text()
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return line.strip("\"' ")
    return ""


def resolve_music_dir():
    """Dossier de musique : celui de music_folder.txt, sinon le dossier "tracks"."""
    chosen = read_config_line()
    if chosen:
        chosen = os.path.expanduser(chosen)
        if not os.path.isabs(chosen):
            chosen = os.path.join(BASE_DIR, chosen)
        if os.path.isdir(chosen):
            return chosen
        log(f"Dossier introuvable : {chosen} -> dossier par defaut utilise")
    return DEFAULT_TRACKS_DIR


def scan_tracks():
    """Cherche les pistes dans le dossier choisi et tous ses sous-dossiers."""
    global tracks, track_meta, music_dir, library_truncated, current_index
    with library_lock:
        new_dir = resolve_music_dir()
        root_label = os.path.basename(os.path.normpath(new_dir)) or new_dir
        found = []
        truncated = False
        if os.path.isdir(new_dir):
            for dirpath, dirnames, filenames in os.walk(new_dir):
                dirnames.sort(key=str.lower)
                for f in sorted(filenames, key=str.lower):
                    if f.lower().endswith(AUDIO_EXT):
                        if len(found) >= MAX_TRACKS:
                            truncated = True
                            break
                        found.append(os.path.relpath(os.path.join(dirpath, f), new_dir))
                if truncated:
                    break
        music_dir = new_dir   # read_meta lit music_dir
        metas = []
        for rel in found:
            meta = read_meta(rel)
            folder = os.path.dirname(rel)
            meta["folder"] = folder.replace(os.sep, " / ") if folder else root_label
            metas.append(meta)
        tracks, track_meta, library_truncated = found, metas, truncated
        if current_index >= len(tracks):
            current_index = 0
        state["track_count"] = len(tracks)
        state["library_version"] += 1


def apply_volume():
    """Applique le volume au lecteur audio (0 si le son est coupe)."""
    pygame.mixer.music.set_volume(0.0 if state["muted"] else state["volume"])


def load_track(index):
    with library_lock:
        _load_track(index)


def _load_track(index):
    global current_index, seek_offset
    if not tracks:
        return
    current_index = index % len(tracks)
    filepath = os.path.join(music_dir, tracks[current_index])
    meta = track_meta[current_index]
    try:
        pygame.mixer.music.load(filepath)
        apply_volume()
        pygame.mixer.music.play()
        seek_offset = 0.0
        state["is_playing"] = True
        state["is_paused"] = False
        state["current_track"] = current_index + 1
        state["track_name"] = meta["title"]
        state["track_artist"] = meta["artist"]
        state["track_timer"] = 0.0
        # Duree : sans mutagen, on la mesure une seule fois avec pygame
        if meta["duration"] <= 0:
            try:
                snd = pygame.mixer.Sound(filepath)
                meta["duration"] = float(snd.get_length())
                del snd
            except Exception:
                pass
        state["track_duration"] = meta["duration"]
    except Exception as e:
        log(f"Erreur: {e}")


def seek_to(pos):
    """Se deplace dans la piste en cours (position en secondes depuis le debut)."""
    global seek_offset
    if not tracks or not (state["is_playing"] or state["is_paused"]):
        return
    pos = max(0.0, float(pos))
    dur = state["track_duration"]
    if dur > 0:
        pos = min(pos, max(0.0, dur - 1.0))
    was_paused = state["is_paused"]
    try:
        pygame.mixer.music.play(start=pos)
    except Exception:
        try:
            pygame.mixer.music.rewind()
            pygame.mixer.music.set_pos(pos)
        except Exception as e:
            log(f"Erreur SEEK: {e}")
            return
    seek_offset = pos
    state["track_timer"] = pos
    if was_paused:
        pygame.mixer.music.pause()


def next_track():
    if not tracks:
        return
    if state["shuffle"]:
        idx = random.randint(0, len(tracks) - 1)
    else:
        idx = (current_index + 1) % len(tracks)
    load_track(idx)


def prev_track():
    if not tracks:
        return
    load_track((current_index - 1) % len(tracks))


def set_message(text, seconds=0):
    """Message court affiche dans le panneau (seconds = duree d'affichage, 0 = jusqu'au prochain message)."""
    global message_until
    state["message"] = text
    message_until = (time.monotonic() + seconds) if seconds > 0 else 0.0


def pick_folder_dialog(initial):
    """Ouvre la fenetre de choix de dossier dans un processus separe. Renvoie (chemin, erreur)."""
    import tempfile
    fd, outfile = tempfile.mkstemp(prefix="mp_pick_", suffix=".txt")
    os.close(fd)
    base = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(__file__)]
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = 0x08000000   # pas de fenetre de console
    text = ""
    try:
        subprocess.run(base + ["--pick-folder", initial, outfile], timeout=900, **kwargs)
        with open(outfile, encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        return "", str(e)
    finally:
        try:
            os.remove(outfile)
        except Exception:
            pass
    if text.startswith("OK:"):
        return text[3:].strip(), ""
    if text.startswith("ERR:"):
        return "", text[4:].strip()
    return "", ""


def choose_folder_worker():
    global choosing_folder, current_index
    try:
        set_message("Folder dialog open on your desktop...")
        path, err = pick_folder_dialog(music_dir)
        if path:
            path = os.path.normpath(path)
            save_music_folder(path)
            with library_lock:
                scan_tracks()
                pygame.mixer.music.stop()
                current_index = 0
                state.update({"is_playing": False, "is_paused": False, "current_track": 0,
                              "track_name": "", "track_artist": "", "track_timer": 0.0,
                              "track_duration": 0.0})
            log(f"Nouveau dossier : {path} ({len(tracks)} pistes)")
            set_message(f"{len(tracks)} tracks loaded", 6)
        elif err:
            log(f"Fenetre de choix de dossier indisponible : {err}")
            if "tkinter" in err.lower() or "tk" in err.lower():
                log("Sous Linux : sudo apt install python3-tk")
                set_message("Folder dialog unavailable (Linux: install python3-tk)", 10)
            else:
                set_message("Folder dialog unavailable", 8)
        else:
            set_message("")
    except Exception as e:
        log(f"Erreur choix du dossier : {e}")
        set_message("Folder selection failed", 8)
    finally:
        choosing_folder = False


def stop_playback():
    """Arrete la musique et remet les etats a zero (utilise quand on arrete le moteur)."""
    global sleep_deadline, sleep_index
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass
    state.update({"is_playing": False, "is_paused": False, "track_timer": 0.0, "sleep_timer": 0})
    sleep_deadline = 0.0
    sleep_index = 0


def on_track_end():
    """Que faire quand la piste se termine, selon le mode de repetition.
    repeat = 0 : pas de repetition (arret a la fin de la liste)
    repeat = 1 : repeter toute la liste
    repeat = 2 : repeter la piste en cours"""
    if state["repeat"] == 2:
        load_track(current_index)
    elif state["repeat"] == 1 or state["shuffle"] or current_index + 1 < len(tracks):
        next_track()
    else:
        pygame.mixer.music.stop()
        state["is_playing"] = False
        state["is_paused"] = False
        state["track_timer"] = 0.0


def handle_command(cmd):
    global sleep_index, sleep_deadline, choosing_folder
    global panel_msg_t, last_client_time
    a = cmd.get("action", "")
    # "t" = heure de creation du message cote panneau. Les messages partent avec 500 ms de retard,
    # et un panneau ferme envoie les siens avec beaucoup de retard (15 a 20 s) : on ignore la
    # fermeture si un message plus recent est deja arrive (le lecteur a ete rouvert entre-temps).
    try:
        t = float(cmd.get("t", 0) or 0)
    except (TypeError, ValueError):
        t = 0
    stale = bool(t) and t < panel_msg_t
    if t and not stale:
        panel_msg_t = t
    if a in ("PANEL_CLOSED", "PANEL_HIDDEN"):
        # Lecteur ferme (icone de la barre d'outils, ou MSFS en fin de vol) : la musique s'arrete.
        if not stale:
            if state["is_playing"] and not state["is_paused"]:
                pause_music("Simulator panel closed: music paused")
            elif last_client_time:
                log("Simulator panel closed")
            last_client_time = 0.0   # plus de panneau : la surveillance de fin de vol n'a plus d'objet
        return
    if a == "PLAY_PAUSE":
        if state["is_paused"]:
            pygame.mixer.music.unpause()
            state["is_paused"] = False
            state["is_playing"] = True
        elif state["is_playing"]:
            pygame.mixer.music.pause()
            state["is_paused"] = True
            state["is_playing"] = False
        elif tracks:
            load_track(current_index)
    elif a == "NEXT":
        next_track()
    elif a == "PREV":
        prev_track()
    elif a == "SHUFFLE":
        state["shuffle"] = 1 - state["shuffle"]
    elif a == "REPEAT":
        state["repeat"] = (state["repeat"] + 1) % 3
    elif a == "SLEEP":
        # Chaque appui : arret -> 15 min -> 30 min -> 60 min -> arret
        sleep_index = (sleep_index + 1) % len(SLEEP_MINUTES)
        minutes = SLEEP_MINUTES[sleep_index]
        if minutes > 0:
            sleep_deadline = time.monotonic() + minutes * 60
            state["sleep_timer"] = minutes * 60
        else:
            sleep_deadline = 0.0
            state["sleep_timer"] = 0
    elif a == "VOLUME":
        state["volume"] = min(1.0, max(0.0, float(cmd.get("value", 0.8))))
        state["muted"] = False          # toucher au volume remet le son
        apply_volume()
    elif a == "MUTE":
        state["muted"] = not state["muted"]
        apply_volume()
    elif a == "SEEK":
        try:
            seek_to(float(cmd.get("value", 0)))
        except Exception as e:
            log(f"Erreur SEEK: {e}")
    elif a == "PLAYTRACK":
        idx = int(cmd.get("value", 1)) - 1
        if 0 <= idx < len(tracks):
            load_track(idx)
    elif a == "SCAN":
        scan_tracks()
    elif a == "CHOOSE_FOLDER":
        if not choosing_folder:
            choosing_folder = True
            threading.Thread(target=choose_folder_worker, daemon=True).start()
    # "STATE" et "LIST" : rien a faire, la reponse est construite dans handler()


def sleep_tick():
    """Met a jour le temps restant du minuteur et arrete la musique a zero."""
    global sleep_index, sleep_deadline
    if sleep_deadline <= 0:
        return
    remaining = sleep_deadline - time.monotonic()
    if remaining > 0:
        state["sleep_timer"] = int(remaining + 0.999)
    else:
        pygame.mixer.music.stop()
        state["is_playing"] = False
        state["is_paused"] = False
        state["track_timer"] = 0.0
        state["sleep_timer"] = 0
        sleep_deadline = 0.0
        sleep_index = 0


def simulator_running():
    """True si MSFS 2020 ou 2024 tourne, False sinon, None si on ne peut pas le savoir."""
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/NH", "/FO", "CSV"], capture_output=True, text=True,
                                 timeout=10, creationflags=0x08000000).stdout.lower()
            return any('"' + n + '"' in out for n in SIM_EXE_NAMES)
        # Linux (Steam / Proton) : on cherche l'executable du simulateur dans la ligne de commande des processus
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    cmdline = f.read().replace(b"\0", b" ").decode("utf-8", "ignore").lower()
            except OSError:
                continue
            if any(n in cmdline for n in SIM_EXE_NAMES):
                return True
        return False
    except Exception:
        return None


def pause_music(reason):
    try:
        pygame.mixer.music.pause()
    except Exception:
        pass
    state["is_paused"] = True
    state["is_playing"] = False
    log(reason)


def panel_watchdog():
    """Met la musique en pause a la fin du vol (crash, retour au menu) ou quand le simulateur
    est ferme. Pendant un vol, le panneau ouvert (lecteur complet ou mini-barre) interroge le
    moteur toutes les secondes ; ferme, il previent le moteur (PANEL_CLOSED), souvent en retard."""
    global last_sim_check
    if not last_client_time or not state["is_playing"] or state["is_paused"]:
        return
    if time.time() - last_client_time > PANEL_TIMEOUT:
        pause_music("Simulator panel gone (flight ended or simulator closed): music paused")
        return
    now = time.monotonic()
    if now - last_sim_check >= 5.0:
        last_sim_check = now
        if simulator_running() is False:
            pause_music("Simulator closed: music paused")


def update_loop():
    global message_until
    while True:
        time.sleep(0.5)
        if state["is_playing"] and not state["is_paused"]:
            if pygame.mixer.music.get_busy():
                try:
                    t = pygame.mixer.music.get_pos()
                    if t >= 0:
                        timer = seek_offset + t / 1000.0
                        if state["track_duration"] > 0:
                            timer = min(timer, state["track_duration"])
                        state["track_timer"] = timer
                except Exception:
                    pass
            else:
                on_track_end()
        sleep_tick()
        panel_watchdog()
        if message_until and time.monotonic() > message_until and not choosing_folder:
            state["message"] = ""
            message_until = 0.0


async def handler(websocket):
    global last_client_time
    try:
        message = await websocket.recv()
        cmd = json.loads(message)
        if cmd.get("action") not in ("PANEL_CLOSED", "PANEL_HIDDEN"):
            last_client_time = time.time()
        handle_command(cmd)
        reply = dict(state)
        # La liste des pistes n'est envoyee que sur demande (SCAN ou LIST)
        if cmd.get("action") in ("SCAN", "LIST"):
            with library_lock:
                reply["playlist"] = [{"title": m["title"], "artist": m["artist"], "folder": m["folder"]}
                                     for m in track_meta]
                reply["truncated"] = library_truncated
                reply["max_tracks"] = MAX_TRACKS
                reply["library_version"] = state["library_version"]
        await websocket.send(json.dumps(reply))
    except Exception as e:
        log(f"WS: {e}")


async def main():
    async with websockets.serve(handler, "127.0.0.1", PORT):
        await asyncio.Future()


class WsServer:
    """Serveur WebSocket demarrable et arretable (utilise par la fenetre)."""

    def __init__(self):
        self.thread = None
        self.loop = None
        self.stop_event = None
        self.status = "stopped"     # stopped / starting / running / error
        self.error = ""

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.status = "starting"
        self.error = ""
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self.loop = loop
        try:
            loop.run_until_complete(self._serve())
            self.status = "stopped"
        except OSError as e:
            self.status = "error"
            self.error = f"Port {PORT} is not available (already in use?)"
            log(f"WebSocket server could not start: {e}")
        except Exception as e:
            self.status = "error"
            self.error = str(e)
            log(f"WebSocket server error: {e}")
        finally:
            self.loop = None
            loop.close()

    async def _serve(self):
        self.stop_event = asyncio.Event()
        async with websockets.serve(handler, "127.0.0.1", PORT):
            self.status = "running"
            log(f"WebSocket server running on ws://127.0.0.1:{PORT}")
            await self.stop_event.wait()
        log("WebSocket server stopped")

    def stop(self):
        loop, ev = self.loop, self.stop_event
        if loop is not None and ev is not None:
            try:
                loop.call_soon_threadsafe(ev.set)
            except RuntimeError:
                pass
        if self.thread:
            self.thread.join(timeout=5)


_engine_ready = False


def init_engine():
    """Prepare le son, lit la bibliotheque et lance la boucle de mise a jour (une seule fois)."""
    global _engine_ready
    if _engine_ready:
        return
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
    scan_tracks()
    log(f"{len(tracks)} pistes dans {music_dir}")
    if library_truncated:
        log(f"ATTENTION : limite de {MAX_TRACKS} pistes atteinte, les suivantes sont ignorees")
    log(f"mutagen (tags et durees) : {'oui' if MutagenFile else 'non, titres lus dans les noms de fichiers'}")
    threading.Thread(target=update_loop, daemon=True).start()
    _engine_ready = True


if __name__ == "__main__":
    # Mode console (sans fenetre) : python music_engine.py
    init_engine()
    log(f"WebSocket sur ws://127.0.0.1:{PORT}")
    asyncio.run(main())
