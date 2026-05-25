#!/usr/bin/env python3
"""
download_icons.py  —  fetch Lucide icons used by Test Case Manager
Run once:  python download_icons.py
Creates an  icons/  folder next to this script.

Verified against Lucide as of 2025 — several icons were renamed when
Lucide dropped numbered suffixes (-2) and reordered compound names.
"""

import os, urllib.request, sys

BASE = "https://raw.githubusercontent.com/lucide-icons/lucide/main/icons"

# ── Every icon the app needs ──────────────────────────────────────────
# Comments show the old name that 404'd → current name used here
ICONS = [
    # Toolbar menus
    "folder",
    "zap",
    "chart-bar-big",      # was: bar-chart-2
    "settings",

    # Navigation / common actions
    "arrow-left",
    "refresh-cw",
    "plus",
    "pencil",
    "trash-2",
    "copy",
    "save",
    "x",
    "check",

    # Test case actions
    "play",
    "download",
    "upload",
    "search",
    "list-filter",        # was: filter
    "tag",
    "paperclip",
    "message-square",

    # Priority indicator circles
    "circle",             # hollow  → draft / low
    "circle-dot",         # ring    → medium (fallback)

    # Status / result icons
    "circle-check-big",   # was: check-circle-2   (passed / active)
    "circle-x",           # was: x-circle         (failed / deprecated)
    "ban",                # blocked
    "skip-forward",       # skipped
    "triangle-alert",     # was: alert-triangle   (warning)

    # Users / roles
    "user",
    "users",
    "crown",
    "eye",
    "log-out",

    # Project management
    "folder-open",
    "archive",
    "activity",
    "layers",             # test suites

    # Security / profile
    "shield",
    "lock",
    "key",
    "monitor",

    # AI generator
    "wand-sparkles",      # was: wand-2

    # Misc
    "globe",              # language selector
    "chevron-down",
    "info",
    "file-text",          # test case / document
]

# ── Aliases: old name → new name ──────────────────────────────────────
# After downloading, alias copies are written so icons.py can use either
# the old or new name without breaking if you already reference them.
ALIASES = {
    "bar-chart-2":    "chart-bar-big",
    "filter":         "list-filter",
    "check-circle-2": "circle-check-big",
    "x-circle":       "circle-x",
    "alert-triangle": "triangle-alert",
    "wand-2":         "wand-sparkles",
}

def download():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
    os.makedirs(out, exist_ok=True)

    ok = fail = skip = 0
    for name in ICONS:
        dest = os.path.join(out, f"{name}.svg")
        if os.path.exists(dest):
            skip += 1
            continue
        url = f"{BASE}/{name}.svg"
        try:
            urllib.request.urlretrieve(url, dest)
            print(f"  ✓  {name}")
            ok += 1
        except Exception as e:
            print(f"  ✗  {name}  ({e})", file=sys.stderr)
            fail += 1

    # Write alias copies so old names still resolve in icons.py
    import shutil
    for old, new in ALIASES.items():
        alias_dest = os.path.join(out, f"{old}.svg")
        new_src    = os.path.join(out, f"{new}.svg")
        if not os.path.exists(alias_dest) and os.path.exists(new_src):
            shutil.copy2(new_src, alias_dest)
            print(f"  ↪  alias  {old}  →  {new}")

    print(f"\nDone — {ok} downloaded, {skip} already present, {fail} failed.")

if __name__ == "__main__":
    download()