#!/usr/bin/env python3
# Music Player - assemble l'archive unique (Windows + Linux) a partir des deux versions deja pretes.
# A lancer a la racine du depot :
#     python build/make_combined_release.py
#
# Il faut dans ce dossier :
#   release/iky_tg-MusicPlayer/                  (version Windows, creee par build/make_release_windows.bat)
#   release/iky_tg-MusicPlayer_Linux.tar.gz      (FACULTATIF : archive Linux creee par build/make_release_linux.sh.
#                                                 Si elle est absente, la partie Linux est prise directement
#                                                 dans les fichiers du depot : tout peut se faire sous Windows.)
import os, sys, shutil, tarfile, zipfile, time

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REL = os.path.join(BASE, "release")
NAME = "iky_tg-MusicPlayer"
WIN_DIR = os.path.join(REL, NAME)
TGZ = os.path.join(REL, NAME + "_Linux.tar.gz")
OUT_ROOT = os.path.join(REL, "combined")
OUT_DIR = os.path.join(OUT_ROOT, NAME)
ZIP_PATH = os.path.join(OUT_ROOT, NAME + ".zip")


def fail(msg):
    print()
    print("ERREUR : " + msg)
    sys.exit(1)


print("=== Music Player : archive unique Windows + Linux ===")
print()

if not os.path.isfile(os.path.join(WIN_DIR, "manifest.json")):
    fail("version Windows introuvable : " + WIN_DIR + "\nLancez d'abord build\\make_release_windows.bat.")
if not os.path.isdir(os.path.join(WIN_DIR, "engine")):
    fail("le dossier 'engine' (programme Windows) est absent de " + WIN_DIR)

# 1) copie de la version Windows
if os.path.isdir(OUT_ROOT):
    shutil.rmtree(OUT_ROOT)
shutil.copytree(WIN_DIR, OUT_DIR)
print("Version Windows copiee.")

# 2) ajout de la partie Linux (dossier engine_linux + README Linux)
LINUX_FILES = [
    ("engine/music_engine.py", "engine_linux/music_engine.py"),
    ("engine/app_common.py", "engine_linux/app_common.py"),
    ("engine/music_player_app.py", "engine_linux/music_player_app.py"),
    ("engine/music_player_gtk.py", "engine_linux/music_player_gtk.py"),
    ("engine/MusicPlayer.png", "engine_linux/MusicPlayer.png"),
    ("engine/linux/install.sh", "engine_linux/install.sh"),
    ("engine/linux/start.sh", "engine_linux/start.sh"),
    ("docs/README_linux.txt", "README_linux.txt"),
]
added = 0
if os.path.isfile(TGZ):
    print("Partie Linux prise dans " + TGZ)
    with tarfile.open(TGZ, "r:gz") as tf:
        for m in tf.getmembers():
            parts = m.name.split("/")
            if parts[0] != NAME or ".." in parts or m.name.startswith("/"):
                continue
            rel = "/".join(parts[1:])
            if m.isdir() or not m.isfile():
                continue
            if rel.startswith("engine_linux/"):
                target = os.path.join(OUT_DIR, *rel.split("/"))
            elif rel == "README.txt":
                target = os.path.join(OUT_DIR, "README_linux.txt")
            else:
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with tf.extractfile(m) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            added += 1
else:
    print("Partie Linux prise directement dans le depot.")
    for src_rel, dst_rel in LINUX_FILES:
        src = os.path.join(BASE, *src_rel.split("/"))
        if not os.path.isfile(src):
            fail("fichier Linux manquant : " + src_rel)
        target = os.path.join(OUT_DIR, *dst_rel.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if src_rel.endswith(".sh"):
            # scripts Linux : fins de ligne Unix obligatoires (meme si le depot a ete recupere sous Windows)
            with open(src, "rb") as f:
                data = f.read().replace(b"\r\n", b"\n")
            with open(target, "wb") as f:
                f.write(data)
        else:
            shutil.copyfile(src, target)
        added += 1
if added == 0 or not os.path.isfile(os.path.join(OUT_DIR, "engine_linux", "install.sh")):
    fail("la partie Linux n'a pas pu etre ajoutee")
print("Partie Linux ajoutee (" + str(added) + " fichiers).")

# 3) une phrase en tete du README Windows pour orienter les utilisateurs Linux
readme = os.path.join(OUT_DIR, "README.txt")
with open(readme, "r", newline="") as f:
    text = f.read()
note = ("LINUX USERS: please read README_linux.txt instead of this file.\r\n"
        "This file describes the Windows installation.\r\n\r\n")
if not text.startswith("LINUX USERS"):
    with open(readme, "w", newline="") as f:
        f.write(note + text)

# 4) archive zip (chemins avec /, scripts .sh executables sous Linux)
with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
    for folder, dirs, files in os.walk(OUT_DIR):
        dirs.sort()
        for fn in sorted(files):
            full = os.path.join(folder, fn)
            arc = os.path.relpath(full, OUT_ROOT).replace(os.sep, "/")
            info = zipfile.ZipInfo.from_file(full, arc)
            info.create_system = 3
            mode = 0o755 if fn.endswith(".sh") else 0o644
            info.external_attr = (0o100000 | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(full, "rb") as src:
                zf.writestr(info, src.read())

size = os.path.getsize(ZIP_PATH) / (1024 * 1024)
print()
print("TERMINE.")
print("Archive : " + ZIP_PATH + "  (%.1f Mo)" % size)
print("Elle contient : la version Windows (engine), la version Linux (engine_linux),")
print("les deux README, les licences et le code source.")
