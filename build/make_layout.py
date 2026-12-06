#!/usr/bin/env python3
# Regenerates mod/layout.json (file list with size and FILETIME date).
# MUST be run after every change to a file in mod/ (otherwise MSFS may ignore the change).
#     python build/make_layout.py
import os, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MOD = os.path.join(ROOT, "mod")
SKIP = {"layout.json", "manifest.json", ".gitkeep"}
items = []
for folder, dirs, files in os.walk(MOD):
    for fn in files:
        if fn in SKIP:
            continue
        full = os.path.join(folder, fn)
        rel = os.path.relpath(full, MOD).replace(os.sep, "/")
        st = os.stat(full)
        filetime = int((st.st_mtime + 11644473600) * 10000000)
        items.append({"path": rel, "size": st.st_size, "date": filetime})
items.sort(key=lambda i: i["path"].lower())
with open(os.path.join(MOD, "layout.json"), "w", newline="\n") as f:
    json.dump({"content": items}, f, indent=4)
    f.write("\n")
print("layout.json written: %d files" % len(items))
if not any(i["path"] == "InGamePanels/musicplayer.spb" for i in items):
    print("WARNING: mod/InGamePanels/musicplayer.spb is missing (compile it with the SDK).")
