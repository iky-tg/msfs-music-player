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
#
# Music Player - fenetre du moteur en GTK3 (Linux)
# Suit le theme du bureau et le mode sombre / clair du systeme.
# Icone de la zone de notification :
#   - XApp.StatusIcon (Cinnamon, MATE, Xfce) : bouton principal = ouvrir la fenetre,
#     autre bouton = menu (Open / Run-Stop engine / Quit)
#   - sinon AppIndicator (GNOME, KDE...) : tous les clics ouvrent le menu
# Si GTK n'est pas disponible, la fenetre tkinter (music_player_app.py) est utilisee.
import music_engine as eng   # traite aussi le mode "--pick-folder" (fenetre de choix de dossier)

import os, sys, signal, threading
import app_common as common

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, Gio, GdkPixbuf
    GTK_ERROR = ""
except Exception as e:      # GTK absent : on se rabattra sur la fenetre tkinter
    Gtk = None
    GTK_ERROR = f"{type(e).__name__}: {e}"

ICON_DIR = os.path.join(os.path.expanduser("~"), ".cache", "music-player-engine")


def pil_to_pixbuf(im):
    data = GLib.Bytes.new(im.tobytes())
    w, h = im.size
    return GdkPixbuf.Pixbuf.new_from_bytes(data, GdkPixbuf.Colorspace.RGB, True, 8, w, h, w * 4)


def save_tray_icons():
    """Ecrit les deux icones (moteur actif / arrete) en PNG : les icones de notification les lisent sur le disque."""
    os.makedirs(ICON_DIR, exist_ok=True)
    on = os.path.join(ICON_DIR, "tray_on.png")
    off = os.path.join(ICON_DIR, "tray_off.png")
    common.make_icon(common.BLUE, common.DARK).save(on)
    common.make_icon(common.GREY, common.DARKGREY).save(off)
    return on, off


class GtkApp:
    def __init__(self, start_hidden=False):
        self.log_seq = 0
        self.ws = eng.WsServer()
        self.tray_kind = None          # "xapp", "appindicator" ou None
        self.tray = None
        self.shown_status = None

        self.follow_color_scheme()
        self.icon_on, self.icon_off = save_tray_icons()
        self.build_window()
        self.build_menu()

        try:
            eng.init_engine()
        except Exception as e:
            eng.log(f"Audio initialisation failed: {e}")
        self.start_tray()
        self.ws.start()

        self.win.get_child().show_all()
        self.log_scroll.hide()
        if not self.hint.get_text():
            self.hint.hide()
        if start_hidden and self.tray_kind:
            pass                       # on reste cache : l'icone permet de rouvrir la fenetre
        else:
            self.win.show()
            if start_hidden:
                self.win.iconify()
        self.refresh()
        GLib.timeout_add(500, self.tick)

    # ---------- mode sombre / clair ----------
    def follow_color_scheme(self):
        """Lit la preference sombre/clair du systeme (portail XDG) et suit ses changements.
        Le theme GTK du bureau est de toute facon applique automatiquement."""
        self.portal = None
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self.portal = Gio.DBusProxy.new_sync(
                bus, Gio.DBusProxyFlags.NONE, None, "org.freedesktop.portal.Desktop",
                "/org/freedesktop/portal/desktop", "org.freedesktop.portal.Settings", None)
            res = self.portal.call_sync("Read", GLib.Variant("(ss)", ("org.freedesktop.appearance", "color-scheme")),
                                        Gio.DBusCallFlags.NONE, 1000, None)
            self.apply_color_scheme(res.unpack()[0])
            self.portal.connect("g-signal", self.on_portal_signal)
        except Exception:
            pass

    def on_portal_signal(self, proxy, sender, signal_name, params):
        if signal_name != "SettingChanged":
            return
        ns, key, value = params.unpack()
        if ns == "org.freedesktop.appearance" and key == "color-scheme":
            self.apply_color_scheme(value)

    @staticmethod
    def apply_color_scheme(value):
        while isinstance(value, (tuple, list)) and value:
            value = value[0]
        if isinstance(value, int):     # 0 = pas de preference, 1 = sombre, 2 = clair
            Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", value == 1)

    # ---------- fenetre ----------
    def build_window(self):
        self.win = Gtk.Window(title=common.APP_TITLE)
        self.win.set_default_size(460, -1)
        self.win.set_resizable(True)
        self.win.set_icon(pil_to_pixbuf(common.make_icon(common.BLUE, common.DARK, 64)))
        self.win.connect("delete-event", self.on_close)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(16)
        self.win.add(box)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.dot = Gtk.Label()
        self.status = Gtk.Label(xalign=0)
        row.pack_start(self.dot, False, False, 0)
        row.pack_start(self.status, True, True, 0)
        box.pack_start(row, False, False, 0)

        self.panel = Gtk.Label(xalign=0)
        self.panel.set_margin_top(6)
        box.pack_start(self.panel, False, False, 0)

        self.folder = Gtk.Label(xalign=0)
        self.folder.set_line_wrap(True)
        self.folder.set_max_width_chars(60)
        self.folder.get_style_context().add_class("dim-label")
        box.pack_start(self.folder, False, False, 0)

        self.hint = Gtk.Label(xalign=0)
        self.hint.set_line_wrap(True)
        self.hint.set_max_width_chars(60)
        box.pack_start(self.hint, False, False, 0)

        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btns.set_margin_top(10)
        self.toggle_btn = Gtk.Button(label="Stop engine")
        self.toggle_btn.connect("clicked", lambda b: self.toggle_engine())
        self.log_btn = Gtk.Button(label="Show logs")
        self.log_btn.connect("clicked", lambda b: self.toggle_logs())
        quit_btn = Gtk.Button(label="Quit")
        quit_btn.connect("clicked", lambda b: self.quit())
        btns.pack_start(self.toggle_btn, False, False, 0)
        btns.pack_start(self.log_btn, False, False, 0)
        btns.pack_end(quit_btn, False, False, 0)
        box.pack_start(btns, False, False, 0)

        self.log_view = Gtk.TextView(editable=False, cursor_visible=False, monospace=True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.CHAR)
        self.log_buf = self.log_view.get_buffer()
        self.log_scroll = Gtk.ScrolledWindow()
        self.log_scroll.set_size_request(-1, 220)
        self.log_scroll.set_margin_top(8)
        self.log_scroll.set_shadow_type(Gtk.ShadowType.IN)
        self.log_scroll.add(self.log_view)
        box.pack_start(self.log_scroll, True, True, 0)

        credit = Gtk.Label()
        credit.set_markup(f"<small>{GLib.markup_escape_text(common.CREDIT_TEXT)}</small>")
        credit.get_style_context().add_class("dim-label")
        credit.set_margin_top(10)
        box.pack_end(credit, False, False, 0)

    def build_menu(self):
        self.menu = Gtk.Menu()
        item_open = Gtk.MenuItem(label="Open")
        item_open.connect("activate", lambda i: self.show_window())
        self.item_toggle = Gtk.MenuItem(label="Stop engine")
        self.item_toggle.connect("activate", lambda i: self.toggle_engine())
        item_quit = Gtk.MenuItem(label="Quit")
        item_quit.connect("activate", lambda i: self.quit())
        for it in (item_open, self.item_toggle, item_quit):
            self.menu.append(it)
        self.menu.show_all()
        self.item_open = item_open

    def toggle_logs(self):
        if self.log_scroll.get_visible():
            self.log_scroll.hide()
            self.log_btn.set_label("Show logs")
            self.win.resize(1, 1)      # la fenetre reprend sa taille compacte
        else:
            self.log_scroll.show()
            self.log_btn.set_label("Hide logs")
            GLib.idle_add(self.scroll_logs_to_end)

    def scroll_logs_to_end(self):
        self.log_view.scroll_to_iter(self.log_buf.get_end_iter(), 0, False, 0, 1)
        return False

    def append_logs(self):
        new = eng.get_logs(self.log_seq)
        if not new:
            return
        for n, line in new:
            self.log_buf.insert(self.log_buf.get_end_iter(), line + "\n")
            self.log_seq = n
        lines = self.log_buf.get_line_count()
        if lines > 1000:
            self.log_buf.delete(self.log_buf.get_start_iter(), self.log_buf.get_iter_at_line(lines - 1000))
        if self.log_scroll.get_visible():
            GLib.idle_add(self.scroll_logs_to_end)

    # ---------- icone de la zone de notification ----------
    def start_tray(self):
        if os.environ.get("MUSICPLAYER_NO_TRAY"):
            eng.log("System tray icon disabled (MUSICPLAYER_NO_TRAY is set): the window will be minimized instead")
            return
        # 1) XApp.StatusIcon : distingue le bouton principal (ouvrir) et l'autre bouton (menu)
        try:
            gi.require_version("XApp", "1.0")
            from gi.repository import XApp
            any_monitor = getattr(XApp.StatusIcon, "any_monitors", None)
            if any_monitor is None or any_monitor():
                icon = XApp.StatusIcon()
                icon.set_name("music-player-engine")
                icon.set_icon_name(self.icon_on)
                icon.set_tooltip_text(common.APP_TITLE)
                icon.set_secondary_menu(self.menu)
                icon.connect("activate", lambda ic, button, t: self.show_window())
                icon.set_visible(True)
                self.tray, self.tray_kind = icon, "xapp"
                eng.log("System tray icon started (XApp): main button opens the window, other button opens the menu")
                return
        except Exception as e:
            eng.log(f"XApp status icon unavailable ({type(e).__name__}: {e})")
        # 2) AppIndicator : tous les clics ouvrent le menu
        for name in ("AyatanaAppIndicator3", "AppIndicator3"):
            try:
                gi.require_version(name, "0.1")
                mod = __import__("gi.repository." + name, fromlist=[name])
                ind = mod.Indicator.new("music-player-engine", self.icon_on,
                                        mod.IndicatorCategory.APPLICATION_STATUS)
                ind.set_status(mod.IndicatorStatus.ACTIVE)
                ind.set_title(common.APP_TITLE)
                ind.set_menu(self.menu)
                ind.set_secondary_activate_target(self.item_open)   # clic molette = ouvrir
                self.tray, self.tray_kind = ind, "appindicator"
                eng.log(f"System tray icon started ({name}): click the icon to open the menu")
                return
            except Exception:
                continue
        eng.log("System tray icon unavailable: the window will be minimized instead")
        self.hint.set_text("No system tray icon on this desktop: closing the window minimizes it.")

    def update_tray(self):
        active = common.engine_active(self.ws)
        self.item_toggle.set_label("Stop engine" if active else "Run engine")
        if not self.tray:
            return
        path = self.icon_on if active else self.icon_off
        tip = common.APP_TITLE + (" - running" if self.ws.status == "running" else " - stopped")
        try:
            if self.tray_kind == "xapp":
                self.tray.set_icon_name(path)
                self.tray.set_tooltip_text(tip)
            else:
                self.tray.set_icon_full(path, tip)
                self.tray.set_title(tip)
        except Exception:
            pass

    # ---------- actions ----------
    def show_window(self):
        self.win.show()
        self.win.deiconify()
        self.win.present()
        return False

    def hide_window(self):
        if self.tray_kind:
            self.win.hide()
        else:
            self.win.iconify()

    def on_close(self, *args):
        self.hide_window()
        return True                    # empeche GTK de detruire la fenetre

    def toggle_engine(self):
        if common.engine_active(self.ws):
            self.ws.stop()
            eng.stop_playback()
            eng.log("Engine stopped by the user")
        else:
            eng.log("Engine started by the user")
            self.ws.start()
        self.refresh()

    def quit(self):
        try:
            self.ws.stop()
        except Exception:
            pass
        eng.stop_playback()
        if self.tray_kind == "xapp":
            try:
                self.tray.set_visible(False)
            except Exception:
                pass
        Gtk.main_quit()

    # ---------- mise a jour reguliere ----------
    def refresh(self):
        text, color = common.status_info(self.ws, eng)
        self.dot.set_markup(f'<span foreground="{color}" size="large">●</span>')
        self.status.set_markup(f"<b>{GLib.markup_escape_text(text)}</b>")
        self.toggle_btn.set_label("Stop engine" if common.engine_active(self.ws) else "Run engine")
        self.panel.set_text(common.panel_text(self.ws, eng))
        self.folder.set_text(common.folder_text(eng))
        if self.ws.status != self.shown_status:
            self.shown_status = self.ws.status
            self.update_tray()
        self.append_logs()

    def tick(self):
        self.refresh()
        return True

    def run(self):
        Gtk.main()


def main():
    if Gtk is None:
        eng.log(f"GTK 3 unavailable ({GTK_ERROR}): using the basic window")
        import music_player_app
        music_player_app.main()
        return

    lock_sock = common.acquire_single_instance()
    if lock_sock is None:
        if common.ask_running_instance_to_show():
            os._exit(0)              # une instance tourne deja : on affiche sa fenetre et on s'arrete ici
        eng.log(f"Single-instance check skipped (port {common.LOCK_PORT} used by another program)")

    GLib.set_prgname("music-player-engine")
    GLib.set_application_name(common.APP_TITLE)
    app = GtkApp(start_hidden=("--minimized" in sys.argv))
    if lock_sock is not None:
        threading.Thread(target=common.serve_single_instance,
                         args=(lock_sock, lambda: GLib.idle_add(app.show_window)), daemon=True).start()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: (app.quit(), False)[1])
    app.run()
    os._exit(0)


if __name__ == "__main__":
    main()
