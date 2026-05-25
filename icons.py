"""
icons.py  —  Lucide SVG icon helper for Test Case Manager
----------------------------------------------------------
Requires:
    pip install PySide6          (QtSvg is bundled with PySide6)
    python download_icons.py     (fetch the .svg files once)

Usage:
    from icons import icon, px

    btn.setIcon(icon("plus"))                          # default colour
    btn.setIcon(icon("trash-2", color="#F85149"))      # danger red
    btn.setIcon(icon("circle-check-big", color=C_GREEN)) # green
    lbl.setPixmap(px("crown", color=C_GOLD, size=16))

Colour constants mirror styles.qss so everything stays in sync.
"""

from __future__ import annotations
import os, sys
from typing import Optional

from PySide6.QtCore import Qt, QByteArray, QSize
from PySide6.QtGui  import QIcon, QPixmap, QPainter, QColor
from PySide6.QtSvg  import QSvgRenderer

# ── Theme colour palette (mirrors styles.qss) ─────────────────────────
C_DEFAULT  = "#E6EDF3"   # text / icon normal
C_MUTED    = "#848D97"   # secondary / disabled
C_BLUE     = "#58A6FF"   # accent / primary action
C_GREEN    = "#238636"   # success / passed
C_ORANGE   = "#FFA657"   # warning / medium priority
C_RED      = "#F85149"   # danger / failed
C_CRITICAL = "#DA3633"   # critical priority
C_GOLD     = "#FFA657"   # owner crown

# ── Priority & status colour helpers ─────────────────────────────────
PRIORITY_COLORS = {
    "low":      C_GREEN,
    "medium":   C_ORANGE,
    "high":     C_RED,
    "critical": C_CRITICAL,
}

STATUS_COLORS = {
    "draft":       C_MUTED,
    "active":      C_GREEN,
    "deprecated":  C_RED,
}

RESULT_ICONS = {
    "passed":  ("circle-check-big", C_GREEN),
    "failed":  ("circle-x",       C_RED),
    "blocked": ("ban",             C_ORANGE),
    "skipped": ("skip-forward",    C_MUTED),
}

PRIORITY_ICONS = {
    "low":      ("circle",  C_GREEN),
    "medium":   ("circle",  C_ORANGE),
    "high":     ("circle",  C_RED),
    "critical": ("circle",  C_CRITICAL),
}

ROLE_ICONS = {
    "owner":  ("crown",  C_GOLD),
    "editor": ("pencil", C_BLUE),
    "viewer": ("eye",    C_MUTED),
}

# ── Icon directory ────────────────────────────────────────────────────
def _icons_dir() -> str:
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS                            # type: ignore[attr-defined]
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "icons")


def _svg_bytes(name: str, color: str) -> Optional[QByteArray]:
    """Load an SVG file and substitute *color* for currentColor."""
    path = os.path.join(_icons_dir(), f"{name}.svg")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        raw = f.read()
    # Lucide uses currentColor — swap it for our tint
    raw = raw.replace(b"currentColor", color.encode())
    return QByteArray(raw)


def px(
    name: str,
    color: str = C_DEFAULT,
    size: int = 16,
) -> QPixmap:
    """Return a tinted QPixmap for *name* at *size* × *size* px."""
    svg = _svg_bytes(name, color)
    if svg is None:
        # Fallback: transparent pixmap (app still runs)
        return QPixmap(size, size)

    renderer = QSvgRenderer(svg)
    pixmap   = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter  = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap


def icon(
    name: str,
    color: str = C_DEFAULT,
    size: int = 16,
) -> QIcon:
    """Return a tinted QIcon. All states use the same tint (hover handled by CSS)."""
    return QIcon(px(name, color, size))


def priority_icon(priority: str, size: int = 14) -> QIcon:
    icon_name, color = PRIORITY_ICONS.get(priority, ("circle", C_MUTED))
    # For a filled look, swap the hollow circle SVG to a small filled circle
    # by adding fill="<color>" to the SVG.  Lucide circles are stroked only,
    # so we patch the bytes directly.
    svg = _svg_bytes(icon_name, color)
    if svg is None:
        return QIcon()
    # Make the circle filled (priority dot)
    patched = bytes(svg).replace(
        b'fill="none"',
        f'fill="{color}"'.encode(),
        1,
    )
    renderer = QSvgRenderer(QByteArray(patched))
    pixmap   = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter  = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


def status_icon(status: str, size: int = 14) -> QIcon:
    color = STATUS_COLORS.get(status, C_MUTED)
    if status == "active":
        return icon("circle-check-big", color, size)
    elif status == "deprecated":
        return icon("circle-x", color, size)
    else:                          # draft
        return icon("circle", color, size)


def result_icon(result: str, size: int = 16) -> QIcon:
    name, color = RESULT_ICONS.get(result, ("circle", C_MUTED))
    return icon(name, color, size)


def role_icon(role: str, size: int = 14) -> QIcon:
    name, color = ROLE_ICONS.get(role, ("user", C_MUTED))
    return icon(name, color, size)