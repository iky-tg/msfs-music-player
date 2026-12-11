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
# Music Player - fenetre du moteur en tkinter + icone dans la zone de notification
# Utilisee sous Windows (et sous Linux si GTK 3 est absent ; sinon voir music_player_gtk.py).
# Les elements communs (icone, verrou une seule instance, textes, credit) sont dans app_common.py.
import music_engine as eng   # traite aussi le mode "--pick-folder" (fenetre de choix de dossier)

import os, sys, time, queue, base64, io, threading
import tkinter as tk
from tkinter import ttk
import tkinter.font as tkfont
import app_common as common
from app_common import APP_TITLE, BLUE, DARK, GREY, DARKGREY, make_icon

try:
    import sv_ttk          # theme "Sun Valley" (style Windows 11, clair et sombre)
except Exception:
    sv_ttk = None

pystray_error = ""
try:
    import pystray
except Exception as e:     # pystray absent ou incompatible : la fenetre fonctionne quand meme
    pystray = None
    pystray_error = f"{type(e).__name__}: {e}"

def system_theme():
    """'dark' ou 'light' selon le mode de Windows (Parametres > Personnalisation > Couleurs)."""
    if sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                light, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return "light" if light else "dark"
        except Exception:
            pass
    return "light"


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

        self.theme = None
        self.theme_counter = 0
        self.build_ui()
        self.apply_theme(system_theme())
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
        self.toggle_btn = ttk.Button(btns, text="Stop engine", command=self.toggle_engine,
                                     style="Accent.TButton" if sv_ttk else "TButton")
        self.toggle_btn.pack(side="left")
        self.log_btn = ttk.Button(btns, text="Show logs", command=self.toggle_logs)
        self.log_btn.pack(side="left", padx=8)
        ttk.Button(btns, text="Quit", command=self.quit).pack(side="right")

        self.credit = ttk.Label(f, text=common.CREDIT_TEXT, foreground=GREY,
                                font=("TkDefaultFont", 8))
        self.credit.pack(side="bottom", pady=(10, 0))

        self.hint_var = tk.StringVar()
        self.hint = ttk.Label(f, textvariable=self.hint_var, wraplength=480, justify="left",
                              foreground="#8a6d00")
        self.hint.pack(anchor="w", pady=(8, 0))

        self.log_frame = ttk.Frame(f)
        self.log_box = tk.Text(self.log_frame, height=12, width=72, state="disabled",
                               font="TkFixedFont", wrap="char", borderwidth=0, highlightthickness=0)
        sb = ttk.Scrollbar(self.log_frame, orient="vertical", command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log_box.pack(side="left", fill="both", expand=True)

    # ---------- theme clair / sombre (suit Windows) ----------
    def apply_theme(self, mode):
        if mode == self.theme:
            return
        self.theme = mode
        dark = (mode == "dark")
        if sv_ttk is not None:
            try:
                sv_ttk.set_theme(mode)
            except Exception as e:
                eng.log(f"Theme unavailable ({e})")
        bg = ttk.Style().lookup("TFrame", "background") or ("#1c1c1c" if dark else "#fafafa")
        try:
            self.dot.config(background=bg)
            self.hint.config(foreground="#e0b84a" if dark else "#8a6d00")
            self.log_box.config(background="#202020" if dark else "#ffffff",
                                foreground="#dddddd" if dark else "#1a1a1a",
                                insertbackground="#dddddd" if dark else "#1a1a1a")
        except Exception:
            pass
        self.set_title_bar(dark)

    def set_title_bar(self, dark):
        """Barre de titre sombre ou claire (Windows 10 version 2004 et plus, Windows 11)."""
        if not sys.platform.startswith("win"):
            return
        try:
            import ctypes
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            value = ctypes.c_int(1 if dark else 0)
            for attr in (20, 19):      # DWMWA_USE_IMMERSIVE_DARK_MODE (et ancienne valeur)
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value),
                                                              ctypes.sizeof(value)) == 0:
                    break
            # petit redimensionnement pour que Windows redessine la barre de titre
            w, h = self.root.winfo_width(), self.root.winfo_height()
            if w > 1 and h > 1:
                self.root.geometry(f"{w + 1}x{h}")
                self.root.update_idletasks()
                self.root.geometry("")       # puis la fenetre reprend sa taille naturelle
        except Exception:
            pass

    def toggle_logs(self):
        self.logs_visible = not self.logs_visible
        if self.logs_visible:
            self.log_frame.pack(fill="both", expand=True, pady=(10, 0))
            self.log_btn.config(text="Hide logs")
            self.root.geometry("")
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
        return common.engine_active(self.ws)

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
        text, color = common.status_info(self.ws, eng)
        self.status_var.set(text)
        self.dot.itemconfig(self.dot_id, fill=color)
        self.toggle_btn.config(text="Stop engine" if self.engine_active() else "Run engine")
        self.panel_var.set(common.panel_text(self.ws, eng))
        self.folder_var.set(common.folder_text(eng))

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
        self.theme_counter += 1
        if self.theme_counter >= 4:            # toutes les 2 secondes
            self.theme_counter = 0
            self.apply_theme(system_theme())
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
    lock_sock = common.acquire_single_instance()
    if lock_sock is None:
        if common.ask_running_instance_to_show():
            # une instance tourne deja : on affiche sa fenetre et on s'arrete ici
            os._exit(0)
        # le port est pris par un autre programme : on demarre quand meme
        eng.log(f"Single-instance check skipped (port {common.LOCK_PORT} used by another program)")
    app = App(start_hidden=("--minimized" in sys.argv))
    if lock_sock is not None:
        threading.Thread(target=common.serve_single_instance,
                         args=(lock_sock, lambda: app.cmdq.put("show")), daemon=True).start()
    app.run()
    os._exit(0)


if __name__ == "__main__":
    main()
