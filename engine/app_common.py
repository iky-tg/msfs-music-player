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
#
# Music Player - elements communs aux deux fenetres du moteur
#   - music_player_app.py : fenetre tkinter (Windows)
#   - music_player_gtk.py : fenetre GTK3 (Linux)
# Tout ce qui ne depend pas de l'apparence est ici, pour ne l'ecrire qu'une fois.
import socket, sys, time

from PIL import Image, ImageDraw

APP_TITLE = "Music Player Engine"
APP_VERSION = "2.1.0"
APP_AUTHOR = "iky_tg"
APP_LICENSE = "GPL-3.0-or-later"
CREDIT_TEXT = f"{APP_TITLE} {APP_VERSION}  ·  © 2026 {APP_AUTHOR}  ·  License {APP_LICENSE}"

BLUE, DARK, GREY, DARKGREY = "#4fc3f7", "#1a2a3a", "#9e9e9e", "#3a3a3a"
# couleurs du voyant d'etat (lisibles en mode clair comme en mode sombre)
COLOR_OK, COLOR_WAIT, COLOR_ERR, COLOR_OFF = "#43a047", "#f9a825", "#e53935", "#9e9e9e"


# ---------- icone ----------
def make_icon(fg, bg, size=64):
    """Dessine l'icone (deux notes liees) en couleur fg sur un carre arrondi bg."""
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n - 1, n - 1], radius=int(n * 0.22), fill=bg)
    k = n * 0.62 / 20.0

    def P(x, y):
        return (n / 2 + (x - 12) * k, n / 2 + (y - 12) * k)

    def ring(cx, cy, R, r):
        d.ellipse([*P(cx - R, cy - R), *P(cx + R, cy + R)], fill=fg)
        d.ellipse([*P(cx - r, cy - r), *P(cx + r, cy + r)], fill=bg)

    ring(6, 18, 4, 2)
    ring(18, 16, 4, 2)
    d.rectangle([*P(8, 5), *P(10, 18)], fill=fg)
    d.rectangle([*P(20, 3), *P(22, 16)], fill=fg)
    d.polygon([P(8, 4.2), P(22, 1.9), P(22, 4.9), P(8, 7.2)], fill=fg)
    return im.resize((size, size), Image.LANCZOS)


# ---------- une seule instance a la fois ----------
# La premiere instance reserve un petit port local (LOCK_PORT). Si une deuxieme
# instance est lancee, elle ne peut pas reserver ce port : elle demande alors a la
# premiere d'afficher sa fenetre, puis elle se ferme.
LOCK_PORT = 8764
LOCK_HELLO = b"MUSICPLAYER_SHOW"
LOCK_REPLY = b"MUSICPLAYER_OK"


def acquire_single_instance():
    """Renvoie le socket de verrou si on est la premiere instance, sinon None."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if sys.platform.startswith("win") and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        s.bind(("127.0.0.1", LOCK_PORT))
        s.listen(5)
        return s
    except OSError:
        s.close()
        return None


def ask_running_instance_to_show():
    """Demande a l'instance deja ouverte d'afficher sa fenetre. True si elle a repondu."""
    try:
        with socket.create_connection(("127.0.0.1", LOCK_PORT), timeout=2) as c:
            c.sendall(LOCK_HELLO)
            return c.recv(64).startswith(LOCK_REPLY)
    except OSError:
        return False


def serve_single_instance(lock_sock, on_show):
    """Thread : ecoute les autres instances et appelle on_show() quand elles le demandent."""
    while True:
        try:
            conn, _ = lock_sock.accept()
        except OSError:
            return
        try:
            conn.settimeout(2)
            if conn.recv(64).startswith(LOCK_HELLO):
                conn.sendall(LOCK_REPLY)
                on_show()
        except OSError:
            pass
        finally:
            conn.close()


# ---------- textes affiches dans la fenetre ----------
def engine_active(ws):
    return ws.status in ("running", "starting")


def status_info(ws, eng):
    """(texte, couleur) de la ligne d'etat du moteur."""
    st = ws.status
    if st == "running":
        return f"Engine running  (ws://127.0.0.1:{eng.PORT})", COLOR_OK
    if st == "starting":
        return "Engine starting...", COLOR_WAIT
    if st == "error":
        return f"Engine error: {ws.error}", COLOR_ERR
    return "Engine stopped", COLOR_OFF


def panel_text(ws, eng):
    if ws.status != "running":
        return "Simulator panel: not connected"
    age = time.time() - eng.last_client_time if eng.last_client_time else None
    if age is not None and age < 5:
        return "Simulator panel: connected"
    return "Simulator panel: waiting for connection..."


def folder_text(eng):
    return f"Music folder: {eng.music_dir}  ({eng.state['track_count']} tracks)"
