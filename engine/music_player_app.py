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
# Music Player - fenetre du moteur + icone dans la zone de notification (Windows et Linux)
import music_engine as eng   # traite aussi le mode "--pick-folder" (fenetre de choix de dossier)

import os, sys, time, queue, base64, io, threading, socket
import tkinter as tk
from tkinter import ttk, scrolledtext
import tkinter.font as tkfont
from PIL import Image, ImageDraw

pystray_error = ""
try:
    import pystray
except Exception as e:     # pystray absent ou incompatible : la fenetre fonctionne quand meme
    pystray = None
    pystray_error = f"{type(e).__name__}: {e}"

APP_TITLE = "Music Player Engine"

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


def serve_single_instance(lock_sock, cmdq):
    """Thread : ecoute les autres instances et affiche la fenetre quand elles le demandent."""
    while True:
        try:
            conn, _ = lock_sock.accept()
        except OSError:
            return
        try:
            conn.settimeout(2)
            if conn.recv(64).startswith(LOCK_HELLO):
                conn.sendall(LOCK_REPLY)
                cmdq.put("show")
        except OSError:
            pass
        finally:
            conn.close()
BLUE, DARK, GREY, DARKGREY = "#4fc3f7", "#1a2a3a", "#9e9e9e", "#3a3a3a"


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


class App:
    def __init__(self, start_hidden=False):
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.minsize(430, 150)
        self.cmdq = queue.Queue()      # ordres venant de l'icone (autre thread)
        self.log_seq = 0
        self.logs_visible = False
        self.ws = eng.WsServer()
        self.tray = None
        self.tray_ok = False
        self.shown_status = None

        self.img_on = make_icon(BLUE, DARK)
        self.img_off = make_icon(GREY, DARKGREY)
        try:
            buf = io.BytesIO()
            self.img_on.save(buf, format="PNG")
            self.window_icon = tk.PhotoImage(data=base64.b64encode(buf.getvalue()))
            self.root.iconphoto(True, self.window_icon)
        except Exception:
            pass

        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        try:
            eng.init_engine()
        except Exception as e:
            eng.log(f"Audio initialisation failed: {e}")
        self.start_tray()
        self.ws.start()
        if start_hidden:
            self.hide_window()
        self.root.after(300, self.tick)

    # ---------- interface ----------
    def build_ui(self):
        f = ttk.Frame(self.root, padding=12)
        f.pack(fill="both", expand=True)

        row = ttk.Frame(f)
        row.pack(fill="x")
        self.dot = tk.Canvas(row, width=14, height=14, highlightthickness=0)
        self.dot_id = self.dot.create_oval(2, 2, 12, 12, fill=GREY, outline="")
        self.dot.pack(side="left")
        self.status_var = tk.StringVar(value="Starting...")
        bold = tkfont.nametofont("TkDefaultFont").copy()
        bold.configure(weight="bold")
        self.bold_font = bold
        ttk.Label(row, textvariable=self.status_var, font=self.bold_font).pack(side="left", padx=8)

        self.panel_var = tk.StringVar()
        self.folder_var = tk.StringVar()
        ttk.Label(f, textvariable=self.panel_var).pack(anchor="w", pady=(8, 0))
        ttk.Label(f, textvariable=self.folder_var, wraplength=480, justify="left").pack(anchor="w", pady=(2, 0))

        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=(12, 0))
        self.toggle_btn = ttk.Button(btns, text="Stop engine", command=self.toggle_engine)
        self.toggle_btn.pack(side="left")
        self.log_btn = ttk.Button(btns, text="Show logs", command=self.toggle_logs)
        self.log_btn.pack(side="left", padx=8)
        ttk.Button(btns, text="Quit", command=self.quit).pack(side="right")

        self.hint_var = tk.StringVar()
        ttk.Label(f, textvariable=self.hint_var, wraplength=480, justify="left",
                  foreground="#8a6d00").pack(anchor="w", pady=(8, 0))

        self.log_frame = ttk.Frame(f)
        self.log_box = scrolledtext.ScrolledText(self.log_frame, height=12, width=72, state="disabled",
                                                 font="TkFixedFont", wrap="char")
        self.log_box.pack(fill="both", expand=True)

    def toggle_logs(self):
        self.logs_visible = not self.logs_visible
        if self.logs_visible:
            self.log_frame.pack(fill="both", expand=True, pady=(10, 0))
            self.log_btn.config(text="Hide logs")
            self.log_box.see("end")
        else:
            self.log_frame.pack_forget()
            self.log_btn.config(text="Show logs")
            self.root.geometry("")      # la fenetre reprend sa taille compacte

    def append_logs(self):
        new = eng.get_logs(self.log_seq)
        if not new:
            return
        self.log_box.config(state="normal")
        for n, line in new:
            self.log_box.insert("end", line + "\n")
            self.log_seq = n
        lines = int(self.log_box.index("end-1c").split(".")[0])
        if lines > 1000:
            self.log_box.delete("1.0", f"{lines - 1000 + 1}.0")
        self.log_box.config(state="disabled")
        self.log_box.see("end")

    # ---------- icone de la zone de notification ----------
    def engine_active(self):
        return self.ws.status in ("running", "starting")

    def start_tray(self):
        if pystray is None or os.environ.get("MUSICPLAYER_NO_TRAY"):
            why = pystray_error or "MUSICPLAYER_NO_TRAY is set"
            eng.log(f"System tray icon unavailable ({why}): the window will be minimized instead")
            return
        try:
            menu = pystray.Menu(
                pystray.MenuItem("Open", lambda icon, item: self.cmdq.put("show"), default=True),
                pystray.MenuItem(lambda item: "Stop engine" if self.engine_active() else "Run engine",
                                 lambda icon, item: self.cmdq.put("toggle")),
                pystray.MenuItem("Quit", lambda icon, item: self.cmdq.put("quit")),
            )
            self.tray = pystray.Icon("MusicPlayerEngine", self.img_on, APP_TITLE, menu)
            if sys.platform.startswith("linux"):
                # Tk n'est pas base sur GObject : l'icone doit avoir sa propre boucle
                threading.Thread(target=self.tray.run, daemon=True).start()
            else:
                self.tray.run_detached()
            self.tray_ok = True
            has_menu = getattr(self.tray, "HAS_MENU", True)
            eng.log(f"System tray icon started (backend: {type(self.tray).__module__}, menu: {'yes' if has_menu else 'no'})")
            if not has_menu:
                self.hint_var.set("Right-click menu not supported on this system: left-click the icon "
                                  "to open this window, and use the buttons above.")
        except Exception as e:
            self.tray = None
            self.tray_ok = False
            eng.log(f"System tray icon unavailable ({e}): the window will be minimized instead")

    def update_tray(self):
        if not self.tray:
            return
        try:
            self.tray.icon = self.img_on if self.engine_active() else self.img_off
            self.tray.title = APP_TITLE + (" - running" if self.ws.status == "running" else " - stopped")
            self.tray.update_menu()
        except Exception:
            pass

    # ---------- actions ----------
    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        try:
            self.root.focus_force()
        except Exception:
            pass

    def hide_window(self):
        if self.tray_ok:
            self.root.withdraw()
        else:
            self.root.iconify()

    def on_close(self):
        self.hide_window()

    def toggle_engine(self):
        if self.engine_active():
            self.ws.stop()
            eng.stop_playback()
            eng.log("Engine stopped by the user")
        else:
            eng.log("Engine started by the user")
            self.ws.start()

    def quit(self):
        try:
            self.ws.stop()
        except Exception:
            pass
        eng.stop_playback()
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()

    # ---------- mise a jour reguliere ----------
    def refresh(self):
        st = self.ws.status
        if st == "running":
            text, color = f"Engine running  (ws://127.0.0.1:{eng.PORT})", "#2e7d32"
        elif st == "starting":
            text, color = "Engine starting...", "#f9a825"
        elif st == "error":
            text, color = f"Engine error: {self.ws.error}", "#c62828"
        else:
            text, color = "Engine stopped", GREY
        self.status_var.set(text)
        self.dot.itemconfig(self.dot_id, fill=color)
        self.toggle_btn.config(text="Stop engine" if self.engine_active() else "Run engine")

        if st == "running":
            age = time.time() - eng.last_client_time if eng.last_client_time else None
            if age is not None and age < 5:
                self.panel_var.set("Simulator panel: connected")
            else:
                self.panel_var.set("Simulator panel: waiting for connection...")
        else:
            self.panel_var.set("Simulator panel: not connected")
        self.folder_var.set(f"Music folder: {eng.music_dir}  ({eng.state['track_count']} tracks)")

        if st != self.shown_status:
            self.shown_status = st
            self.update_tray()
        self.append_logs()

    def tick(self):
        try:
            while True:
                cmd = self.cmdq.get_nowait()
                if cmd == "show":
                    self.show_window()
                elif cmd == "toggle":
                    self.toggle_engine()
                elif cmd == "quit":
                    self.quit()
                    return
        except queue.Empty:
            pass
        try:
            self.refresh()
        except tk.TclError:
            return
        self.root.after(500, self.tick)

    def run(self):
        self.root.mainloop()


def main():
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)   # texte net sur ecrans haute resolution
        except Exception:
            pass
    lock_sock = acquire_single_instance()
    if lock_sock is None:
        if ask_running_instance_to_show():
            # une instance tourne deja : on affiche sa fenetre et on s'arrete ici
            os._exit(0)
        # le port est pris par un autre programme : on demarre quand meme
        eng.log(f"Single-instance check skipped (port {LOCK_PORT} used by another program)")
    app = App(start_hidden=("--minimized" in sys.argv))
    if lock_sock is not None:
        threading.Thread(target=serve_single_instance, args=(lock_sock, app.cmdq), daemon=True).start()
    app.run()
    os._exit(0)


if __name__ == "__main__":
    main()
