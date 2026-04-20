#!/usr/bin/env python3
"""
Quick CMD — A Modern Linux Mint System Toolkit
Version: 2.0.0
Production-ready GTK3 application for Linux system management

A beautiful GTK3 graphical application for managing common Linux Mint
system tasks including updates, upgrades, shutdown, restart, cleanup,
and system information — all with one click.

Dependencies (pre-installed on Linux Mint):
  - python3
  - python3-gi
  - gir1.2-gtk-3.0

NOTE: The 'gi' import warnings in IDEs are normal - GTK3 uses GObject
Introspection which may not be recognized by all Python linters. The
application runs correctly when executed with python3.
"""

# type: ignore
import gi  # type: ignore

gi.require_version("Gtk", "3.0")  # type: ignore
from gi.repository import Gtk, Gdk, GLib, Gio, GdkPixbuf, Pango  # type: ignore
import subprocess
import threading
import os
import sys
import platform
import time
import urllib.request
import json
import re
import signal

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Constants
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
APP_ID = "com.quickcmd.app"
APP_NAME = "Quick CMD"
APP_VERSION = "2.0.0"

# Detect install location vs. development
_local_dir = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(_local_dir, "style.css")):
    # If style.css exists next to this file, we are in development mode
    BASE_DIR = _local_dir
elif os.path.exists("/usr/share/quickcmd/app.py"):
    BASE_DIR = "/usr/share/quickcmd"
else:
    BASE_DIR = _local_dir


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SVG Icon Helpers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _svg(paths, color="#6ee7b7", sw=2):
    """Build a complete SVG string from inline path data."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="{sw}" stroke-linecap="round" '
        f'stroke-linejoin="round">{paths}</svg>'
    )


def svg_to_pixbuf(svg_string, size=32):
    """Render an SVG string into a GdkPixbuf at the given size."""
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.set_size(size, size)
    loader.write(svg_string.encode("utf-8"))
    loader.close()
    return loader.get_pixbuf()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# App Icon SVG  (terminal prompt on mint-green gradient)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
APP_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#34d399"/>
      <stop offset="100%" stop-color="#059669"/>
    </linearGradient>
  </defs>
  <rect x="8" y="8" width="240" height="240" rx="48" fill="url(#bg)"/>
  <!-- Terminal Prompt -->
  <path d="M52 80 L96 116 L52 152" stroke="#ffffff" stroke-width="20" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  <line x1="104" y1="168" x2="144" y2="168" stroke="#ffffff" stroke-width="20" stroke-linecap="round"/>
  <!-- Lightning Bolt -->
  <path d="M160 48 L128 128 L152 128 L144 208 L200 112 L176 112 Z" fill="#fbbf24" stroke="#ffffff" stroke-width="6" stroke-linejoin="round"/>
</svg>"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Modern SVG Icon Set  (Feather-style, 24×24 viewBox)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ICONS = {
    # ── System Management ────────────────────────────────────────
    "update": _svg(
        '<path d="M21.5 2v6h-6"/>'
        '<path d="M2.5 22v-6h6"/>'
        '<path d="M21.34 15.57a10 10 0 0 1-17.17 2.35"/>'
        '<path d="M2.66 8.43a10 10 0 0 1 17.17-2.35"/>'
    ),
    "upgrade": _svg(
        '<path d="M12 19V5"/>'
        '<path d="M5 12l7-7 7 7"/>'
        '<line x1="4" y1="21" x2="20" y2="21"/>'
    ),
    "full_upgrade": _svg(
        '<path d="M12 19V7"/>'
        '<path d="M5 14l7-7 7 7"/>'
        '<path d="M5 6l7-5 7 5"/>'
        '<line x1="4" y1="22" x2="20" y2="22"/>'
    ),
    "clean": _svg(
        '<path d="M3 6h18"/>'
        '<path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>'
        '<path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>'
        '<line x1="10" y1="11" x2="10" y2="17"/>'
        '<line x1="14" y1="11" x2="14" y2="17"/>'
    ),
    "fix": _svg(
        '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0'
        "l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91"
        'a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94L14.7 6.3z"/>'
    ),
    "cache": _svg(
        '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0'
        "l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4"
        'a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>'
        '<polyline points="3.27 6.96 12 12.01 20.73 6.96"/>'
        '<line x1="12" y1="22.08" x2="12" y2="12"/>'
    ),
    "flatpak": _svg(
        '<rect x="2" y="3" width="20" height="14" rx="2"/>'
        '<line x1="8" y1="21" x2="16" y2="21"/>'
        '<line x1="12" y1="17" x2="12" y2="21"/>'
        '<path d="M7 8h4"/><path d="M7 11h6"/>'
    ),
    "python": _svg(
        '<path d="M12 2a4 4 0 0 0-4 4v2h8v2H8a4 4 0 0 1-4 4v4a4 4 0 0 0 4 4h2v-2h-4v-2h8a4 4 0 0 0 4-4v-4a4 4 0 0 0-4-4h-2V6a4 4 0 0 0-4-4z"/>'
        '<circle cx="9" cy="5" r="1"/>'
        '<circle cx="15" cy="19" r="1"/>',
        color="#38bdf8",
    ),
    "uninstall": _svg(
        '<rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>'
        '<line x1="9" y1="9" x2="15" y2="15"/>'
        '<line x1="15" y1="9" x2="9" y2="15"/>',
        color="#f87171",
    ),
    # ── Power Management ─────────────────────────────────────────
    "shutdown": _svg(
        '<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/>'
        '<line x1="12" y1="2" x2="12" y2="12"/>',
        color="#f87171",
    ),
    "restart": _svg(
        '<path d="M21.5 2v6h-6"/><path d="M21.34 15.57a10 10 0 1 1-.57-8.38"/>',
        color="#fbbf24",
    ),
    "suspend": _svg(
        '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>', color="#c084fc"
    ),
    "lock": _svg(
        '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>'
        '<path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
        color="#60a5fa",
    ),
    "logout": _svg(
        '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>'
        '<polyline points="16 17 21 12 16 7"/>'
        '<line x1="21" y1="12" x2="9" y2="12"/>',
        color="#fb923c",
    ),
    # ── System Information ───────────────────────────────────────
    "sysinfo": _svg(
        '<rect x="2" y="3" width="20" height="14" rx="2" ry="2"/>'
        '<line x1="8" y1="21" x2="16" y2="21"/>'
        '<line x1="12" y1="17" x2="12" y2="21"/>',
        color="#38bdf8",
    ),
    "disk": _svg(
        '<circle cx="12" cy="12" r="10"/>'
        '<circle cx="12" cy="12" r="3"/>'
        '<line x1="12" y1="2" x2="12" y2="9"/>',
        color="#38bdf8",
    ),
    "memory": _svg(
        '<rect x="4" y="4" width="16" height="16" rx="2"/>'
        '<rect x="9" y="9" width="6" height="6"/>'
        '<path d="M15 2v2"/><path d="M15 20v2"/>'
        '<path d="M2 15h2"/><path d="M2 9h2"/>'
        '<path d="M20 15h2"/><path d="M20 9h2"/>'
        '<path d="M9 2v2"/><path d="M9 20v2"/>',
        color="#38bdf8",
    ),
    "network": _svg(
        '<circle cx="12" cy="12" r="10"/>'
        '<line x1="2" y1="12" x2="22" y2="12"/>'
        '<path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10'
        ' 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
        color="#38bdf8",
    ),
    "processes": _svg(
        '<line x1="18" y1="20" x2="18" y2="10"/>'
        '<line x1="12" y1="20" x2="12" y2="4"/>'
        '<line x1="6" y1="20" x2="6" y2="14"/>',
        color="#38bdf8",
    ),
    # ── Network & Utils ───────────────────────────────────────
    "logs": _svg(
        '<path d="M4 22h14a2 2 0 0 0 2-2V7.5L14.5 2H6a2 2 0 0 0-2 2v4"/><polyline points="14 2 14 8 20 8"/><path d="M2 15h10"/><path d="M2 18h10"/>',
        color="#f43f5e",
    ),
    "freemem": _svg(
        '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
        color="#a855f7",
    ),
    "ports": _svg(
        '<rect x="2" y="14" width="20" height="8" rx="2" ry="2"/><rect x="2" y="2" width="20" height="8" rx="2" ry="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/>',
        color="#10b981",
    ),
    "ping": _svg(
        '<path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/>',
        color="#0ea5e9",
    ),
    "flushdns": _svg(
        '<polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>',
        color="#3b82f6",
    ),
    "grub": _svg(
        '<path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
        color="#8b5cf6",
    ),
    # ── Dev Tools & Apps ──────────────────────────────────────
    "nodejs": _svg(
        '<path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>',
        color="#22c55e",
    ),
    "go": _svg(
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>', color="#0ea5e9"
    ),
    "java": _svg(
        '<path d="M18 8h1a4 4 0 0 1 0 8h-1"/><path d="M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8z"/><line x1="6" y1="1" x2="6" y2="4"/><line x1="10" y1="1" x2="10" y2="4"/><line x1="14" y1="1" x2="14" y2="4"/>',
        color="#f97316",
    ),
    "rust": _svg(
        '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>', color="#f97316"
    ),
    "c_cpp": _svg(
        '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
        color="#3b82f6",
    ),
    "chrome": _svg(
        '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4"/><line x1="21.17" y1="8" x2="12" y2="8"/><line x1="3.95" y1="6.06" x2="8.54" y2="14"/><line x1="10.88" y1="21.94" x2="15.46" y2="14"/>',
        color="#ef4444",
    ),
    # ── Installable Apps icons ─────────────────────────────────
    "vscode": _svg(
        '<rect x="2" y="2" width="20" height="20" rx="3"/><path d="M8 12l4-4 4 4"/><path d="M12 8v8"/>',
        color="#007acc",
    ),
    "vlc": _svg(
        '<polygon points="12 2 22 20 2 20"/><line x1="12" y1="10" x2="12" y2="16"/>',
        color="#f97316",
    ),
    "brave": _svg(
        '<path d="M12 2L3 6v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V6z"/><path d="M9 12l2 2 4-4"/>',
        color="#ef4444",
    ),
    "firefox": _svg(
        '<circle cx="12" cy="12" r="10"/><path d="M12 2c-2.76 4-2.76 8 0 12-4-4-4-8 0-12z"/><path d="M2 12c4 2.76 8 2.76 12 0-4 4-8 4-12 0z"/>',
        color="#f97316",
    ),
    "discord": _svg(
        '<path d="M20.317 4.37a19.79 19.79 0 0 0-4.885-1.515.07.07 0 0 0-.073.035c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.07.07 0 0 0-.073-.035A19.74 19.74 0 0 0 3.677 4.37a.06.06 0 0 0-.029.027C.533 9.046-.32 13.58.099 18.057a.08.08 0 0 0 .028.05 19.9 19.9 0 0 0 5.993 3.03.07.07 0 0 0 .077-.028 14.09 14.09 0 0 0 1.226-1.994.07.07 0 0 0-.038-.098 13.15 13.15 0 0 1-1.872-.892.07.07 0 0 1-.007-.117c.126-.094.252-.192.372-.292a.07.07 0 0 1 .071-.01c3.928 1.793 8.18 1.793 12.062 0a.07.07 0 0 1 .072.009c.12.1.246.199.373.293a.07.07 0 0 1-.006.117c-.598.35-1.22.645-1.873.892a.07.07 0 0 0-.038.098 15.84 15.84 0 0 0 1.226 1.994.07.07 0 0 0 .077.028 19.84 19.84 0 0 0 6.002-3.03.08.08 0 0 0 .028-.05c.5-5.177-.838-9.674-3.549-13.66a.06.06 0 0 0-.03-.028z"/>',
        color="#7289da",
    ),
    "spotify": _svg(
        '<circle cx="12" cy="12" r="10"/><path d="M8 13.5c2.5-1 5.5-1 8 0"/><path d="M7 10.5c3-1.33 7-1.33 10 0"/><path d="M9 16.5c2-0.67 4-0.67 6 0"/>',
        color="#1db954",
    ),
    "zoom": _svg(
        '<rect x="2" y="6" width="13" height="12" rx="2"/><path d="M22 8l-6 4 6 4V8z"/>',
        color="#2d8cff",
    ),
    "gimp": _svg(
        '<path d="m9.06 11.9 8.07-8.06a2.85 2.85 0 1 1 4.03 4.03l-8.06 8.08"/><path d="M7.07 14.94c-1.66 0-3 1.35-3 3.02 0 1.33-2.5 1.52-2 2.02 1.08 1.1 2.49 2.02 4 2.02 2.2 0 4-1.8 4-4.04a3.01 3.01 0 0 0-3-3.02z"/>',
        color="#f59e0b",
    ),
    "obs": _svg(
        '<circle cx="12" cy="12" r="10"/><line x1="14.31" y1="8" x2="20.05" y2="17.94"/><line x1="9.69" y1="8" x2="21.17" y2="8"/><line x1="7.38" y1="12" x2="13.12" y2="2.06"/><line x1="9.69" y1="16" x2="3.95" y2="6.06"/><line x1="14.31" y1="16" x2="2.83" y2="16"/><line x1="16.62" y1="12" x2="10.88" y2="21.94"/>',
        color="#cbd5e1",
    ),
    "docker": _svg(
        '<rect x="2" y="10" width="20" height="8" rx="2"/><path d="M6 10V6h4v4"/><path d="M10 10V8h4v2"/><path d="M14 10V6h4v4"/><path d="M22 14c0 0-1-2-4-2"/>',
        color="#0db7ed",
    ),
    "git": _svg(
        '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M6 9v6"/><path d="M9 6h6.5a3.5 3.5 0 0 1 0 7H9"/>',
        color="#f05133",
    ),
    "wget": _svg(
        '<path d="M4 16v1a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-1"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
        color="#a855f7",
    ),
    "curl": _svg(
        '<path d="M8 6l4-4 4 4"/><path d="M12 2v13"/><path d="M3 15s1 5 9 5 9-5 9-5"/>',
        color="#10b981",
    ),
    "htop": _svg(
        '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>', color="#22c55e"
    ),
    "neofetch": _svg(
        '<rect x="3" y="3" width="18" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/><path d="M7 8h6"/><path d="M7 11h9"/>',
        color="#60a5fa",
    ),
    "ssh": _svg(
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
        color="#22c55e",
    ),
    "ufw": _svg(
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/>',
        color="#f87171",
    ),
    "timeshift": _svg(
        '<polyline points="12 8 12 12 14 14"/><path d="M3.05 11a9 9 0 1 1 .5 4"/><polyline points="3 16 3 11 8 11"/>',
        color="#fbbf24",
    ),
    "virtualbox": _svg(
        '<rect x="2" y="4" width="20" height="16" rx="2"/><rect x="6" y="8" width="8" height="6" rx="1"/><path d="M18 8v2"/><path d="M18 13v1"/>',
        color="#183a61",
    ),
    "keepassxc": _svg(
        '<path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>',
        color="#6ee7b7",
    ),
    "telegram": _svg(
        '<path d="M22 2L11 13"/><path d="M22 2L15 22 11 13 2 9l20-7z"/>',
        color="#2aabee",
    ),
    "bottles": _svg(
        '<path d="M6 2h12l-1 18H7L6 2z"/><path d="M9 6h6"/><path d="M9 10h6"/><path d="M9 14h6"/>',
        color="#c084fc",
    ),
    "gnome_tweaks": _svg(
        '<path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>',
        color="#6ee7b7",
    ),
    "stacer": _svg(
        '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
        color="#a855f7",
    ),
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Action Definitions  (sections → items)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTIONS = [
    {
        "title": "🔧  System Management",
        "items": [
            {
                "id": "update",
                "title": "Update",
                "desc": "Refresh package list",
                "cmd": "apt update",
                "root": True,
                "category": "system",
            },
            {
                "id": "upgrade",
                "title": "Upgrade",
                "desc": "Upgrade all packages",
                "cmd": "apt upgrade -y",
                "root": True,
                "category": "system",
            },
            {
                "id": "full_upgrade",
                "title": "Full Upgrade",
                "desc": "Complete system upgrade",
                "cmd": "apt full-upgrade -y",
                "root": True,
                "category": "system",
            },
            {
                "id": "clean",
                "title": "Clean Up",
                "desc": "Remove unused packages",
                "cmd": "apt autoremove -y && apt autoclean",
                "root": True,
                "category": "system",
            },
            {
                "id": "fix",
                "title": "Fix Broken",
                "desc": "Repair broken packages",
                "cmd": "apt --fix-broken install -y",
                "root": True,
                "category": "system",
            },
            {
                "id": "cache",
                "title": "Clear Cache",
                "desc": "Free APT cache space",
                "cmd": "apt clean",
                "root": True,
                "category": "system",
            },
            {
                "id": "flatpak",
                "title": "Flatpak Update",
                "desc": "Update Flatpak apps",
                "cmd": "flatpak update -y",
                "root": False,
                "category": "system",
            },
            {
                "id": "uninstall",
                "title": "Uninstall App",
                "desc": "Remove a package",
                "cmd": None,
                "root": False,
                "handler": "uninstall_app",
                "category": "system",
            },
        ],
    },
    {
        "title": "⏻  Power Management",
        "items": [
            {
                "id": "shutdown",
                "title": "Shutdown",
                "desc": "Power off computer",
                "cmd": "systemctl poweroff",
                "root": False,
                "confirm": True,
                "category": "power",
            },
            {
                "id": "restart",
                "title": "Restart",
                "desc": "Reboot system",
                "cmd": "systemctl reboot",
                "root": False,
                "confirm": True,
                "category": "power",
            },
            {
                "id": "suspend",
                "title": "Suspend",
                "desc": "Enter sleep mode",
                "cmd": "systemctl suspend",
                "root": False,
                "category": "power",
            },
            {
                "id": "lock",
                "title": "Lock Screen",
                "desc": "Lock your session",
                "cmd": "loginctl lock-session",
                "root": False,
                "category": "power",
            },
            {
                "id": "logout",
                "title": "Log Out",
                "desc": "End current session",
                "cmd": "cinnamon-session-quit --logout --no-prompt",
                "root": False,
                "confirm": True,
                "category": "power",
            },
        ],
    },
    {
        "title": "ℹ️  System Information",
        "items": [
            {
                "id": "sysinfo",
                "title": "System Info",
                "desc": "View OS details",
                "cmd": None,
                "root": False,
                "handler": "show_sysinfo",
                "category": "info",
            },
            {
                "id": "disk",
                "title": "Disk Usage",
                "desc": "Check storage space",
                "cmd": "df -h --total -x tmpfs -x devtmpfs -x efivarfs",
                "root": False,
                "category": "info",
            },
            {
                "id": "memory",
                "title": "Memory",
                "desc": "RAM & swap usage",
                "cmd": "free -h",
                "root": False,
                "category": "info",
            },
            {
                "id": "network",
                "title": "Network",
                "desc": "View connections",
                "cmd": 'ip -brief addr && echo "" && ip route',
                "root": False,
                "category": "info",
            },
            {
                "id": "processes",
                "title": "Top Processes",
                "desc": "Resource consumers",
                "cmd": "ps aux --sort=-%mem | head -16",
                "root": False,
                "category": "info",
            },
        ],
    },
    {
        "title": "🛠  Utilities & Network",
        "items": [
            {
                "id": "grub",
                "title": "Update GRUB",
                "desc": "Regenerate boot config",
                "cmd": "update-grub",
                "root": True,
                "category": "system",
            },
            {
                "id": "freemem",
                "title": "Free Memory",
                "desc": "Drop page caches",
                "cmd": "sync && sysctl -w vm.drop_caches=3",
                "root": True,
                "category": "power",
            },
            {
                "id": "logs",
                "title": "Clean Logs",
                "desc": "Vacuum system journals",
                "cmd": "journalctl --vacuum-time=3d && journalctl --vacuum-size=50M",
                "root": True,
                "category": "system",
            },
            {
                "id": "ports",
                "title": "Active Ports",
                "desc": "List listening ports",
                "cmd": "ss -tulnp",
                "root": True,
                "category": "info",
            },
            {
                "id": "ping",
                "title": "Ping Internet",
                "desc": "Test connection to 1.1.1.1",
                "cmd": "ping -c 4 1.1.1.1",
                "root": False,
                "category": "info",
            },
            {
                "id": "flushdns",
                "title": "Flush DNS",
                "desc": "Clear DNS resolver cache",
                "cmd": "resolvectl flush-caches",
                "root": True,
                "category": "system",
            },
        ],
    },
    {
        "title": "💻  Developer Tools",
        "items": [
            {
                "id": "python",
                "title": "Python",
                "desc": "Python3 & Dev Tools",
                "cmd": "apt update && apt install -y python3 python3-pip python3-venv build-essential",
                "root": True,
                "category": "system",
            },
            {
                "id": "nodejs",
                "title": "Node.js",
                "desc": "Node.js & npm",
                "cmd": "apt update && apt install -y nodejs npm",
                "root": True,
                "category": "system",
            },
            {
                "id": "go",
                "title": "Go / Golang",
                "desc": "Go compiler",
                "cmd": "apt update && apt install -y golang-go",
                "root": True,
                "category": "info",
            },
            {
                "id": "rust",
                "title": "Rust",
                "desc": "Rustup installer",
                "cmd": 'curl --proto "=https" --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y',
                "root": False,
                "category": "power",
            },
            {
                "id": "java",
                "title": "Java JDK",
                "desc": "Default Java JDK",
                "cmd": "apt update && apt install -y default-jdk",
                "root": True,
                "category": "power",
            },
            {
                "id": "c_cpp",
                "title": "C/C++",
                "desc": "GCC, GDB & CMake",
                "cmd": "apt update && apt install -y build-essential cmake gdb",
                "root": True,
                "category": "system",
            },
        ],
    },
    {
        "title": "🔒  Security & Backup",
        "items": [
            {
                "id": "ufw",
                "title": "Enable UFW",
                "desc": "Activate firewall",
                "cmd": "ufw enable && ufw status verbose",
                "root": True,
                "category": "system",
            },
            {
                "id": "ssh",
                "title": "Install SSH",
                "desc": "OpenSSH server",
                "cmd": "apt update && apt install -y openssh-server && systemctl enable ssh && systemctl start ssh",
                "root": True,
                "category": "system",
            },
            {
                "id": "keepassxc",
                "title": "KeePassXC",
                "desc": "Password manager",
                "cmd": "apt update && apt install -y keepassxc",
                "root": True,
                "category": "system",
            },
            {
                "id": "timeshift",
                "title": "Timeshift",
                "desc": "System backup",
                "cmd": "apt update && apt install -y timeshift",
                "root": True,
                "category": "system",
            },
        ],
    },
    {
        "title": "⚙️  System Tools",
        "items": [
            {
                "id": "htop",
                "title": "htop",
                "desc": "Interactive process viewer",
                "cmd": "apt update && apt install -y htop",
                "root": True,
                "category": "system",
            },
            {
                "id": "neofetch",
                "title": "Neofetch",
                "desc": "System info display",
                "cmd": "apt update && apt install -y neofetch",
                "root": True,
                "category": "system",
            },
            {
                "id": "stacer",
                "title": "Stacer",
                "desc": "System optimizer & monitor",
                "cmd": "apt update && apt install -y stacer",
                "root": True,
                "category": "system",
            },
            {
                "id": "gnome_tweaks",
                "title": "GNOME Tweaks",
                "desc": "Desktop customization",
                "cmd": "apt update && apt install -y gnome-tweaks",
                "root": True,
                "category": "system",
            },
            {
                "id": "virtualbox",
                "title": "VirtualBox",
                "desc": "Virtual machine manager",
                "cmd": "apt update && apt install -y virtualbox",
                "root": True,
                "category": "system",
            },
            {
                "id": "docker",
                "title": "Docker",
                "desc": "Container runtime",
                "cmd": "curl -fsSL https://get.docker.com | sh && usermod -aG docker $SUDO_USER",
                "root": True,
                "category": "system",
            },
            {
                "id": "wget",
                "title": "wget & curl",
                "desc": "Download tools",
                "cmd": "apt update && apt install -y wget curl",
                "root": True,
                "category": "system",
            },
            {
                "id": "git",
                "title": "Git",
                "desc": "Version control",
                "cmd": "apt update && apt install -y git",
                "root": True,
                "category": "system",
            },
        ],
    },
    {
        "title": "📦  Essential Apps",
        "items": [
            {
                "id": "chrome",
                "title": "Google Chrome",
                "desc": "Google web browser",
                "cmd": "if [ ! -f /tmp/chrome.deb ]; then wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb; fi && apt install -f -y /tmp/chrome.deb && rm /tmp/chrome.deb",
                "root": True,
                "category": "system",
            },
            {
                "id": "brave",
                "title": "Brave Browser",
                "desc": "Privacy-first browser",
                "cmd": "curl -fsS https://dl.brave.com/install.sh | sh",
                "root": False,
                "category": "system",
            },
            {
                "id": "firefox",
                "title": "Firefox",
                "desc": "Mozilla web browser",
                "cmd": "apt update && apt install -y firefox",
                "root": True,
                "category": "system",
            },
            {
                "id": "vscode",
                "title": "VS Code",
                "desc": "Code editor",
                "cmd": 'if [ ! -f /tmp/vscode.deb ]; then wget -q -O /tmp/vscode.deb "https://code.visualstudio.com/sha/download?build=stable&os=linux-deb-x64"; fi && apt install -f -y /tmp/vscode.deb && rm /tmp/vscode.deb',
                "root": True,
                "category": "system",
            },
            {
                "id": "vlc",
                "title": "VLC",
                "desc": "Media player",
                "cmd": "apt update && apt install -y vlc",
                "root": True,
                "category": "system",
            },
            {
                "id": "gimp",
                "title": "GIMP",
                "desc": "Image editor",
                "cmd": "apt update && apt install -y gimp",
                "root": True,
                "category": "system",
            },
            {
                "id": "obs",
                "title": "OBS Studio",
                "desc": "Screen recorder",
                "cmd": "apt update && apt install -y obs-studio",
                "root": True,
                "category": "system",
            },
            {
                "id": "discord",
                "title": "Discord",
                "desc": "Chat & voice app",
                "cmd": 'if [ ! -f /tmp/discord.deb ]; then wget -q -O /tmp/discord.deb "https://discord.com/api/download?platform=linux&format=deb"; fi && apt install -f -y /tmp/discord.deb && rm /tmp/discord.deb',
                "root": True,
                "category": "system",
            },
            {
                "id": "telegram",
                "title": "Telegram",
                "desc": "Messenger",
                "cmd": "apt update && apt install -y telegram-desktop",
                "root": True,
                "category": "system",
            },
            {
                "id": "spotify",
                "title": "Spotify",
                "desc": "Music streaming",
                "cmd": 'curl -sS https://download.spotify.com/debian/pubkey_6224F9941A8AA6D1.gpg | gpg --dearmor --yes -o /etc/apt/trusted.gpg.d/spotify.gpg && echo "deb http://repository.spotify.com stable non-free" | tee /etc/apt/sources.list.d/spotify.list && apt update && apt install -y spotify-client',
                "root": True,
                "category": "system",
            },
            {
                "id": "zoom",
                "title": "Zoom",
                "desc": "Video conferencing",
                "cmd": "if [ ! -f /tmp/zoom.deb ]; then wget -q -O /tmp/zoom.deb https://zoom.us/client/latest/zoom_amd64.deb; fi && apt install -f -y /tmp/zoom.deb && rm /tmp/zoom.deb",
                "root": True,
                "category": "system",
            },
            {
                "id": "bottles",
                "title": "Bottles",
                "desc": "Run Windows software",
                "cmd": "flatpak install -y flathub com.usebottles.bottles",
                "root": False,
                "category": "system",
            },
        ],
    },
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Main Window
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class QuickCmdWindow(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.set_title(APP_NAME)
        self.set_default_size(1000, 740)
        self.set_position(Gtk.WindowPosition.CENTER)

        self.running_process = None
        self.cancel_flag = False

        self._load_icon()
        self._load_css()
        
        # Prefer dark theme globally for this app
        settings = Gtk.Settings.get_default()
        if settings:
            settings.set_property("gtk-application-prefer-dark-theme", True)
            
        self._build_ui()

    # ── Initialization ────────────────────────────────────────────

    def _load_icon(self):
        """Set window icon from embedded SVG."""
        try:
            self.set_icon(svg_to_pixbuf(APP_ICON_SVG, 64))
        except Exception:
            pass  # non-critical

    @staticmethod
    def _get_os_logo_widget(size=28):
        """Return a Gtk.Image with the system OS logo."""
        # Cache icon theme to avoid repeated lookups
        icon_theme = Gtk.IconTheme.get_default()

        # Debug: Print desktop environment
        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "Unknown")
        print(f"DEBUG: Desktop environment: {desktop}")

        # Priority order for Linux Mint icons
        os_icon_names = [
            "distributor-logo-linux-mint",
            "start-here-linux-mint",
            "linuxmint-logo",
            "distributor-logo-linuxmint",
            "start-here-linuxmint",
            "mint-logo",
            "linux-mint-logo",
            "distributor-logo-mint",
            "start-here-mint",
            "distributor-logo",
            "start-here",
            "linux-logo",
            "tux",
            "system-logo",
        ]

        # Try GTK theme icons first
        for icon_name in os_icon_names:
            try:
                if icon_theme.has_icon(icon_name):
                    pixbuf = icon_theme.load_icon(icon_name, size, 0)
                    if pixbuf:
                        print(f"DEBUG: Found icon: {icon_name}")
                        return QuickCmdWindow._create_logo_image(pixbuf)
            except Exception:
                continue

        # Try desktop environment specific icons
        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
        if "cinnamon" in desktop:
            cinnamon_icons = ["cinnamon", "cinnamon-logo", "linuxmint-logo"]
            for icon_name in cinnamon_icons:
                try:
                    if icon_theme.has_icon(icon_name):
                        pixbuf = icon_theme.load_icon(icon_name, size, 0)
                        if pixbuf:
                            return QuickCmdWindow._create_logo_image(pixbuf)
                except Exception:
                    continue

        # Fallback: Try common system paths (prioritized)
        logo_paths = [
            "/usr/share/icons/Mint-X/places/128/distributor-logo-linux-mint.svg",
            "/usr/share/icons/Mint-X/places/48/distributor-logo-linux-mint.png",
            "/usr/share/icons/Mint-X/places/128/start-here-linux-mint.svg",
            "/usr/share/icons/Mint-X/places/48/start-here-linux-mint.png",
            "/usr/share/icons/LinuxMint/scalable/places/distributor-logo.svg",
            "/usr/share/icons/hicolor/scalable/places/distributor-logo.svg",
            "/usr/share/icons/LinuxMint/scalable/places/start-here.svg",
            "/usr/share/icons/hicolor/scalable/places/start-here.svg",
            "/usr/share/pixmaps/linuxmint-logo.png",
            "/usr/share/pixmaps/distributor-logo.png",
            "/usr/share/pixmaps/start-here.png",
            "/usr/share/icons/hicolor/48x48/places/distributor-logo.png",
            "/usr/share/icons/hicolor/48x48/places/start-here.png",
        ]

        for logo_path in logo_paths:
            if os.path.exists(logo_path):
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(
                        logo_path, size, size
                    )
                    print(f"DEBUG: Found logo file: {logo_path}")
                    return QuickCmdWindow._create_logo_image(pixbuf)
                except Exception:
                    continue

        # Final fallback: Use app icon
        try:
            pixbuf = svg_to_pixbuf(APP_ICON_SVG, size)
            return QuickCmdWindow._create_logo_image(pixbuf)
        except Exception:
            return None

    @staticmethod
    def _create_logo_image(pixbuf):
        """Helper to create a styled logo image."""
        img = Gtk.Image.new_from_pixbuf(pixbuf)
        img.set_margin_start(4)
        img.set_margin_end(2)
        img.get_style_context().add_class("mc-os-logo")
        return img

    def _load_css(self):
        """Load the GTK CSS stylesheet."""
        try:
            provider = Gtk.CssProvider()
            css_path = os.path.join(BASE_DIR, "style.css")

            if os.path.exists(css_path):
                provider.load_from_path(css_path)
            else:
                # Minimal fallback so the app always works
                provider.load_from_data(b"window{background:#0f1419}")

            # Try to get the default screen, fallback gracefully
            try:
                screen = Gdk.Screen.get_default()
                if screen:
                        Gtk.StyleContext.add_provider_for_screen(
                            screen,
                            provider,
                            Gtk.STYLE_PROVIDER_PRIORITY_USER,
                        )
            except Exception:
                # If screen access fails, try display-based approach
                try:
                    display = Gdk.Display.get_default()
                    if display:
                            Gtk.StyleContext.add_provider_for_screen(
                                display.get_default_screen(),
                                provider,
                                Gtk.STYLE_PROVIDER_PRIORITY_USER,
                            )
                except Exception:
                    # Final fallback: just continue without custom CSS
                    pass
        except Exception:
            # CSS loading is not critical, continue without it
            pass

    # ── UI Construction ───────────────────────────────────────────

    def _build_ui(self):
        """Assemble the main interface."""
        # ── Header bar ────────────────────────────────────
        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.set_title(APP_NAME)
        header.set_subtitle(f"v{APP_VERSION}  ·  Linux System Toolkit")
        header.get_style_context().add_class("mc-header")
        self.set_titlebar(header)

        about_btn = Gtk.Button(label="About")
        about_btn.get_style_context().add_class("mc-header-btn")
        about_btn.connect("clicked", self._on_about)
        header.pack_end(about_btn)

        self.update_btn = Gtk.Button(label="Check for Updates")
        self.update_btn.get_style_context().add_class("mc-header-btn")
        self.update_btn.connect("clicked", self._on_check_updates)
        header.pack_end(self.update_btn)

        # ── Window style ──────────────────────────────────
        self.get_style_context().add_class("mc-window")

        # ── Main vertical box ─────────────────────────────
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(main_box)

        # ── Paned split: top = scrollable content, bottom = output
        paned = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        main_box.pack_start(paned, True, True, 0)

        # ── Scrollable content area ───────────────────────
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_min_content_height(380)
        paned.pack1(scrolled, True, False)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        content.set_margin_start(28)
        content.set_margin_end(28)
        content.set_margin_top(20)
        content.set_margin_bottom(20)
        scrolled.add(content)

        # Welcome card
        content.pack_start(self._create_welcome_card(), False, False, 0)

        # Action sections
        for section in SECTIONS:
            content.pack_start(self._create_section(section), False, False, 0)

        # ── Output terminal ───────────────────────────────
        paned.pack2(self._create_output_area(), False, True)
        paned.set_position(460)

        self.show_all()

    # ── Welcome Card ──────────────────────────────────────────────

    def _create_welcome_card(self):
        """Top card showing user, hostname, and system summary."""
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=20)
        card.get_style_context().add_class("mc-welcome-card")

        # Left side: Text content
        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        text_box.set_hexpand(True)

        # Greeting
        user = os.environ.get("USER", "User")
        greeting = Gtk.Label()
        greeting.set_markup(
            f'<span size="x-large" weight="bold" '
            f'foreground="#e6edf3">Welcome, {GLib.markup_escape_text(user)}</span>'
        )
        greeting.set_halign(Gtk.Align.START)
        text_box.pack_start(greeting, False, False, 0)

        # System subtitle
        hostname = os.uname().nodename
        os_name = self._get_os_name()
        kernel = os.uname().release
        uptime = self._get_uptime()

        info_label = Gtk.Label()
        info_label.set_markup(
            f'<span foreground="#8899aa">{GLib.markup_escape_text(hostname)} · '
            f"{GLib.markup_escape_text(os_name)} · Kernel {GLib.markup_escape_text(kernel)}</span>"
        )
        info_label.set_halign(Gtk.Align.START)
        info_label.set_line_wrap(True)
        text_box.pack_start(info_label, False, False, 0)

        uptime_label = Gtk.Label()
        uptime_label.set_markup(
            f'<span foreground="#6ee7b7" weight="semibold">⏱ Uptime: {GLib.markup_escape_text(uptime)}</span>'
        )
        uptime_label.set_halign(Gtk.Align.START)
        text_box.pack_start(uptime_label, False, False, 0)

        card.pack_start(text_box, True, True, 0)

        # Right side: OS Logo
        logo = self._get_os_logo_widget(size=72)
        if logo:
            logo_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            logo_box.set_halign(Gtk.Align.END)
            logo_box.set_valign(Gtk.Align.CENTER)
            logo_box.pack_start(logo, False, False, 0)
            card.pack_start(logo_box, False, False, 0)

        return card

    # ── Section & Card Builders ───────────────────────────────────

    def _create_section(self, section):
        """Build a labelled section with a FlowBox of cards."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)

        # Section title
        title = Gtk.Label()
        title.set_markup(
            f'<span size="large" weight="bold" foreground="#c9d1d9">'
            f"{GLib.markup_escape_text(section['title'])}</span>"
        )
        title.set_halign(Gtk.Align.START)
        title.get_style_context().add_class("mc-section-title")
        box.pack_start(title, False, False, 0)

        # Flow box grid
        flow = Gtk.FlowBox()
        flow.set_max_children_per_line(7)
        flow.set_min_children_per_line(2)
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_homogeneous(True)
        flow.set_column_spacing(12)
        flow.set_row_spacing(12)

        for item in section["items"]:
            flow.add(self._create_card(item))

        box.pack_start(flow, False, False, 0)
        return box

    def _create_card(self, item):
        """Create a single action card (button with icon + text)."""
        btn = Gtk.Button()
        btn.get_style_context().add_class("mc-card")
        btn.get_style_context().add_class(f"mc-card-{item.get('category', 'system')}")
        btn.set_tooltip_text(f"{item['title']}: {item['desc']}")
        btn.connect("clicked", self._on_card_clicked, item)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(14)
        box.set_margin_bottom(14)
        box.set_margin_start(6)
        box.set_margin_end(6)

        # SVG icon
        icon_id = item["id"]
        if icon_id in ICONS:
            try:
                pixbuf = svg_to_pixbuf(ICONS[icon_id], 30)
                icon_widget = Gtk.Image.new_from_pixbuf(pixbuf)
            except Exception:
                icon_widget = Gtk.Label(label="●")
        else:
            icon_widget = Gtk.Label(label="●")
        box.pack_start(icon_widget, False, False, 0)

        # Title
        title = Gtk.Label(label=item["title"])
        title.get_style_context().add_class("mc-card-title")
        box.pack_start(title, False, False, 0)

        # Description
        desc = Gtk.Label(label=item["desc"])
        desc.get_style_context().add_class("mc-card-desc")
        box.pack_start(desc, False, False, 0)

        btn.add(box)
        return btn

    # ── Output Area ───────────────────────────────────────────────

    def _create_output_area(self):
        """Terminal-style output panel at the bottom."""
        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        frame.get_style_context().add_class("mc-output-frame")
        frame.set_margin_start(28)
        frame.set_margin_end(28)
        frame.set_margin_bottom(20)
        frame.set_margin_top(8)

        # ── Header row ────────────────────────────────────
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.get_style_context().add_class("mc-output-header")

        # Use a Label dot instead of Gtk.Spinner — reliable color via markup
        self.spinner_dot = Gtk.Label()
        self.spinner_dot.set_markup('<span foreground="#3a4a5a" size="large">●</span>')
        self.spinner_dot.set_valign(Gtk.Align.CENTER)
        self.spinner_dot.set_margin_start(18)
        self.spinner_dot.set_margin_top(10)
        self.spinner_dot.set_margin_bottom(10)
        hdr.pack_start(self.spinner_dot, False, False, 6)

        self.status_label = Gtk.Label(label="Terminal Output")
        self.status_label.get_style_context().add_class("mc-output-label")
        self.status_label.set_halign(Gtk.Align.START)
        self.status_label.set_margin_top(10)
        self.status_label.set_margin_bottom(10)
        hdr.pack_start(self.status_label, True, True, 0)

        # Force Stop
        self.force_stop_btn = Gtk.Button(label="Force Stop")
        self.force_stop_btn.get_style_context().add_class("mc-force-btn")
        self.force_stop_btn.connect("clicked", self._on_force_stop)
        self.force_stop_btn.set_sensitive(False)
        self.force_stop_btn.set_valign(Gtk.Align.CENTER)
        self.force_stop_btn.set_margin_top(10)
        self.force_stop_btn.set_margin_bottom(10)
        self.force_stop_btn.set_margin_end(18)
        hdr.pack_end(self.force_stop_btn, False, False, 0)

        # Cancel
        self.cancel_btn = Gtk.Button(label="Cancel")
        self.cancel_btn.get_style_context().add_class("mc-cancel-btn")
        self.cancel_btn.connect("clicked", self._on_cancel)
        self.cancel_btn.set_sensitive(False)
        self.cancel_btn.set_valign(Gtk.Align.CENTER)
        self.cancel_btn.set_margin_top(10)
        self.cancel_btn.set_margin_bottom(10)
        self.cancel_btn.set_margin_end(8)
        hdr.pack_end(self.cancel_btn, False, False, 0)

        # Clear
        clear_btn = Gtk.Button(label="Clear")
        clear_btn.get_style_context().add_class("mc-clear-btn")
        clear_btn.connect("clicked", self._on_clear_output)
        clear_btn.set_valign(Gtk.Align.CENTER)
        clear_btn.set_margin_top(10)
        clear_btn.set_margin_bottom(10)
        clear_btn.set_margin_end(8)
        hdr.pack_end(clear_btn, False, False, 0)

        frame.pack_start(hdr, False, False, 0)

        # ── Text view ─────────────────────────────────────
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        sw.set_min_content_height(140)
        sw.get_style_context().add_class("mc-output-scroll")

        self.output_view = Gtk.TextView()
        self.output_view.set_editable(False)
        self.output_view.set_cursor_visible(False)
        self.output_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.output_view.get_style_context().add_class("mc-terminal")
        self.output_view.set_left_margin(14)
        self.output_view.set_right_margin(14)
        self.output_view.set_top_margin(10)
        self.output_view.set_bottom_margin(10)

        buf = self.output_view.get_buffer()
        buf.create_tag("command", foreground="#60a5fa", weight=Pango.Weight.BOLD)
        buf.create_tag("success", foreground="#4ade80")
        buf.create_tag("error", foreground="#f87171")
        buf.create_tag("info", foreground="#8899aa")
        buf.create_tag("output", foreground="#c9d1d9")
        buf.create_tag("separator", foreground="#30363d")

        sw.add(self.output_view)
        frame.pack_start(sw, True, True, 0)

        self._append_output("Ready — click an action card to get started.\n", "info")
        return frame

    # ── Event Handling ────────────────────────────────────────────

    def _on_card_clicked(self, _btn, item):
        """Dispatch when the user clicks an action card."""
        # Prevent concurrent commands
        if self.running_process is not None:
            self._show_dialog(
                Gtk.MessageType.INFO,
                "Busy",
                "A command is already running. Please wait or cancel it first.",
            )
            return

        # Confirmation for dangerous actions
        if item.get("confirm"):
            if not self._confirm(
                f"Are you sure you want to {item['title'].lower()}?",
                "This action will affect your system.",
            ):
                return

        # Special handlers (system info)
        handler = item.get("handler")
        if handler and hasattr(self, f"_handle_{handler}"):
            getattr(self, f"_handle_{handler}")()
            return

        # Standard command execution
        cmd = item.get("cmd")
        if cmd:
            self._run_command(cmd, item.get("root", False), item["title"])

    def _on_clear_output(self, _btn):
        buf = self.output_view.get_buffer()
        buf.set_text("")
        self._append_output("Ready — click an action card to get started.\n", "info")

    def _on_cancel(self, _btn):
        if self.running_process:
            self.cancel_flag = True
            self.cancel_btn.set_sensitive(False)
            self.force_stop_btn.set_sensitive(True)

    def _on_force_stop(self, _btn):
        """Violently stop the running process, potentially using pkexec."""
        if self.running_process:
            self.cancel_flag = True
            pid = self.running_process.pid
            self.force_stop_btn.set_sensitive(False)
            
            # 1. Try normal kill first
            try:
                os.kill(pid, signal.SIGKILL)
                self._append_output("\n⚠ Force stopped (SIGKILL).\n", "error")
            except PermissionError:
                # 2. If permission denied, use pkexec to kill
                self._append_output("\n⚠ Permission denied. Attempting root kill...\n", "info")
                threading.Thread(target=self._root_kill, args=(pid,), daemon=True).start()
            except Exception as e:
                self._append_output(f"\n✗ Force stop failed: {e}\n", "error")

    def _root_kill(self, pid):
        """Use pkexec to kill a process."""
        try:
            # Note: We use shell=False for security, pkexec handles args
            subprocess.run(["pkexec", "kill", "-9", str(pid)], check=True)
            GLib.idle_add(self._append_output, "\n✓ Process terminated via root kill.\n", "success")
        except Exception as e:
            GLib.idle_add(self._append_output, f"\n✗ Root kill failed: {e}\n", "error")

    def _on_about(self, _btn):
        about = Gtk.AboutDialog()
        about.set_transient_for(self)
        about.set_modal(True)
        about.set_program_name(APP_NAME)
        about.set_version(APP_VERSION)
        about.set_comments(
            "A modern, one-click system toolkit for Linux Mint.\n"
            "Manage updates, power, cleanup, and view system info."
        )
        about.set_copyright("© 2026 Quick CMD")
        about.set_license_type(Gtk.License.GPL_3_0)
        about.set_website("https://github.com/iamrony27/quickcmd")
        about.set_website_label("GitHub")
        try:
            about.set_logo(svg_to_pixbuf(APP_ICON_SVG, 96))
        except Exception:
            pass
        about.run()
        about.destroy()

    def _on_check_updates(self, btn):
        import webbrowser

        webbrowser.open("https://github.com/iamrony27/quickcmd")
        btn.set_sensitive(False)
        threading.Thread(
            target=self._check_updates_thread, args=(btn,), daemon=True
        ).start()

    def _check_updates_thread(self, btn):
        import urllib.request, json

        url = "https://api.github.com/repos/iamrony27/quickcmd/releases/latest"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "QuickCmd"})
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())
                latest_version = data.get("tag_name", "").lstrip("v")

            # Validate version string
            if not latest_version or not all(
                part.isdigit() for part in latest_version.split(".")
            ):
                raise ValueError("Invalid version format received from GitHub")

            def ver_tuple(v):
                return tuple(int(x) for x in v.split(".") if x.isdigit())

            current_tuple = ver_tuple(APP_VERSION)
            latest_tuple = ver_tuple(latest_version)

            if latest_tuple > current_tuple:
                msg = f"A new version ({latest_version}) is available!\nYou are currently running v{APP_VERSION}.\nVisit GitHub to download the latest setup file."
                GLib.idle_add(self._show_update_dialog, msg, data.get("html_url"))
            else:
                GLib.idle_add(
                    self._show_dialog,
                    Gtk.MessageType.INFO,
                    "Up to Date",
                    f"You are running the latest version (v{APP_VERSION}).",
                )
        except urllib.error.HTTPError as e:
            if e.code == 404:
                GLib.idle_add(
                    self._show_dialog,
                    Gtk.MessageType.INFO,
                    "No Releases Available",
                    "This appears to be a development version.\nNo public releases are available yet.\nCheck back later for updates!",
                )
            else:
                GLib.idle_add(
                    self._show_dialog,
                    Gtk.MessageType.ERROR,
                    "Check Failed",
                    f"HTTP error while checking for updates: {e.code}",
                )
        except Exception as e:
            GLib.idle_add(
                self._show_dialog,
                Gtk.MessageType.ERROR,
                "Check Failed",
                f"Could not connect to GitHub to check for updates.\nError: {str(e)}",
            )
        finally:
            GLib.idle_add(self._reset_update_btn, btn)

    def _reset_update_btn(self, btn):
        btn.set_sensitive(True)
        btn.set_label("Check for Updates")

    def _show_update_dialog(self, msg, url):
        dlg = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            destroy_with_parent=True,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text="Update Available!",
        )
        dlg.format_secondary_text(msg)
        if url:
            visit_btn = dlg.add_button("Visit GitHub", Gtk.ResponseType.APPLY)
            visit_btn.get_style_context().add_class("suggested-action")

        resp = dlg.run()
        if resp == Gtk.ResponseType.APPLY and url:
            subprocess.Popen(["xdg-open", url])
        dlg.destroy()

    # ── Command Execution ─────────────────────────────────────────

    def _run_command(self, cmd, as_root, title):
        """Launch a command (optionally via pkexec) in a background thread."""
        self.cancel_flag = False

        self._append_output(f"\n{'─' * 64}\n", "separator")
        self._append_output(f"$ {'sudo ' if as_root else ''}{cmd}\n", "command")

        # Update UI state
        self.spinner_dot.set_markup('<span foreground="#4ade80" size="large">●</span>')
        self.spinner_dot.get_style_context().add_class("mc-status-pulse")
        self.status_label.set_text(f"Running: {title}…")
        self.cancel_btn.set_sensitive(True)
        self.force_stop_btn.set_sensitive(True)

        # Build the command list
        shell_chars = ("&&", "||", "|", ";", ">")
        if as_root:
            if any(c in cmd for c in shell_chars):
                full_cmd = ["pkexec", "bash", "-c", cmd]
            else:
                full_cmd = ["pkexec"] + cmd.split()
        else:
            full_cmd = ["bash", "-c", cmd]

        thread = threading.Thread(
            target=self._command_thread,
            args=(full_cmd, title),
            daemon=True,
        )
        thread.start()

    def _command_thread(self, cmd, title):
        """Worker thread — runs command and streams output."""
        process = None
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1,
            )
            self.running_process = process

            # Read output line by line
            for line in iter(process.stdout.readline, ""):
                if self.cancel_flag:
                    self._terminate_process_safely(process)
                    if process.poll() is None:
                        # Process refused to terminate gracefully (likely root)
                        GLib.idle_add(
                            self._append_output, 
                            "\n⚠ Gentle cancel failed. Use 'Force Stop' if needed.\n", 
                            "info"
                        )
                        self.cancel_flag = False  # Reset so we keep streaming output
                    else:
                        GLib.idle_add(
                            self._append_output, "\n⚠ Cancelled by user.\n", "error"
                        )
                        return
                GLib.idle_add(self._append_output, line, "output")

            # Wait for process to complete
            process.wait()
            rc = process.returncode

            if not self.cancel_flag:
                self._handle_command_result(rc, title)

        except FileNotFoundError:
            GLib.idle_add(
                self._append_output,
                "\n✗ Required program not found (pkexec or bash).\n",
                "error",
            )
        except OSError as exc:
            GLib.idle_add(
                self._append_output, f"\n✗ Command execution failed: {exc}\n", "error"
            )
        finally:
            if process and process.poll() is None:
                self._terminate_process_safely(process)
            self.running_process = None
            GLib.idle_add(self._command_finished)

    def _handle_command_result(self, return_code, title):
        """Handle command completion based on return code."""
        if return_code == 0:
            msg, tag = f"\n✓ {title} completed successfully.\n", "success"
        elif return_code == 126:
            msg, tag = "\n⚠ Authentication was dismissed.\n", "info"
        elif return_code == 127:
            msg, tag = "\n✗ Not authorized or command not found.\n", "error"
        else:
            msg, tag = f"\n✗ {title} exited with code {return_code}.\n", "error"

        GLib.idle_add(self._append_output, msg, tag)

    def _terminate_process_safely(self, process):
        """Safely terminate a subprocess."""
        try:
            process.terminate()
            process.wait(timeout=2.0)
        except PermissionError:
            # Handle processes running as root (like pkexec subprocesses)
            pass 
        except subprocess.TimeoutExpired:
            try:
                process.kill()
                process.wait(timeout=1.0)
            except (subprocess.TimeoutExpired, OSError):
                pass
        except Exception:
            pass

    def _command_finished(self):
        """Reset UI after a command finishes."""
        self.spinner_dot.set_markup('<span foreground="#3a4a5a" size="large">●</span>')
        self.spinner_dot.get_style_context().remove_class("mc-status-pulse")
        self.status_label.set_text("Terminal Output")
        self.cancel_btn.set_sensitive(False)
        self.force_stop_btn.set_sensitive(False)

    # ── Output Helpers ────────────────────────────────────────────

    def _append_output(self, text, tag_name=None):
        """Thread-safe: append colored text and auto-scroll."""
        buf = self.output_view.get_buffer()
        end = buf.get_end_iter()
        if tag_name:
            buf.insert_with_tags_by_name(end, text, tag_name)
        else:
            buf.insert(end, text)
        # Auto-scroll
        end = buf.get_end_iter()
        mark = buf.create_mark(None, end, False)
        self.output_view.scroll_to_mark(mark, 0, True, 0, 1.0)
        buf.delete_mark(mark)

    # ── Special Handlers ──────────────────────────────────────────

    def _handle_show_sysinfo(self):
        """Gather and display comprehensive system information."""
        self._append_output(f"\n{'─' * 64}\n", "separator")
        self._append_output("$ System Information\n\n", "command")

        # Collect all info efficiently
        info_lines = self._collect_system_info()
        self._append_output("\n".join(info_lines) + "\n", "output")
        self._append_output("\n✓ System information retrieved.\n", "success")

    def _collect_system_info(self):
        """Collect system information efficiently."""
        lines = []
        uname_info = os.uname()

        # Basic OS info (fast)
        lines.extend(
            [
                f"  OS:          {self._get_os_name()}",
                f"  Kernel:      {uname_info.release}",
                f"  Arch:        {platform.machine()}",
                f"  Hostname:    {uname_info.nodename}",
                f"  User:        {os.environ.get('USER', 'N/A')}",
                f"  Desktop:     {os.environ.get('XDG_CURRENT_DESKTOP', 'N/A')}",
                f"  Session:     {os.environ.get('XDG_SESSION_TYPE', 'N/A')}",
                f"  Uptime:      {self._get_uptime()}",
            ]
        )

        # CPU info (fast file read)
        try:
            with open("/proc/cpuinfo", "r") as f:
                for line in f:
                    if line.startswith("model name"):
                        cpu_name = line.split(":", 1)[1].strip()
                        lines.append(f"  CPU:         {cpu_name}")
                        break
        except OSError:
            pass

        # CPU cores
        cores = os.cpu_count()
        if cores:
            lines.append(f"  CPU Cores:   {cores}")

        # Memory info (single subprocess call)
        try:
            result = subprocess.run(
                ["free", "-h"], capture_output=True, text=True, timeout=3
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    if line.startswith("Mem:"):
                        parts = line.split()
                        if len(parts) >= 3:
                            lines.append(
                                f"  Memory:      {parts[2]} used / {parts[1]} total"
                            )
                    elif line.startswith("Swap:"):
                        parts = line.split()
                        if len(parts) >= 3:
                            lines.append(
                                f"  Swap:        {parts[2]} used / {parts[1]} total"
                            )
        except (subprocess.SubprocessError, subprocess.TimeoutExpired):
            pass

        # GPU info (optional, can be slow)
        try:
            result = subprocess.run(
                ["lspci"], capture_output=True, text=True, timeout=2
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    if "VGA" in line or "3D" in line:
                        gpu = line.split(":", 2)[-1].strip()
                        lines.append(f"  GPU:         {gpu}")
                        break
        except (subprocess.SubprocessError, subprocess.TimeoutExpired):
            pass

        return lines

    def _handle_uninstall_app(self):
        """Open the uninstaller dialog."""
        dlg = AppUninstallerDialog(self)
        dlg.present()


    # ── Utility Methods ───────────────────────────────────────────

    @staticmethod
    def _get_os_name():
        """Read PRETTY_NAME from /etc/os-release."""
        try:
            with open("/etc/os-release") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=", 1)[1].strip().strip('"')
        except Exception:
            pass
        return platform.platform()

    @staticmethod
    def _get_uptime():
        """Human-readable uptime from /proc/uptime."""
        try:
            with open("/proc/uptime") as f:
                secs = float(f.read().split()[0])
            d = int(secs // 86400)
            h = int((secs % 86400) // 3600)
            m = int((secs % 3600) // 60)
            parts = []
            if d:
                parts.append(f"{d}d")
            if h:
                parts.append(f"{h}h")
            parts.append(f"{m}m")
            return " ".join(parts)
        except Exception:
            return "Unknown"

    def _confirm(self, primary, secondary=""):
        """Show a YES/NO confirmation dialog.  Returns True if YES."""
        dlg = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            destroy_with_parent=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.YES_NO,
            text=primary,
        )
        if secondary:
            dlg.format_secondary_text(secondary)
        resp = dlg.run()
        dlg.destroy()
        return resp == Gtk.ResponseType.YES

    def _show_dialog(self, msg_type, title, text):
        """Generic modal dialog."""
        dlg = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            destroy_with_parent=True,
            message_type=msg_type,
            buttons=Gtk.ButtonsType.OK,
            text=title,
        )
        dlg.format_secondary_text(text)
        dlg.run()
        dlg.destroy()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# App Uninstaller Dialog
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class AppUninstallerDialog(Gtk.Dialog):
    def __init__(self, parent):
        super().__init__(title="Uninstall Applications", transient_for=parent, flags=0)
        self.set_default_size(500, 600)
        self.set_modal(True)
        self.parent_app = parent

        self.get_style_context().add_class("mc-window")

        box = self.get_content_area()
        box.set_spacing(0)

        # Header
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        hdr.set_margin_top(16)
        hdr.set_margin_bottom(16)
        hdr.set_margin_start(20)
        hdr.set_margin_end(20)

        title_lbl = Gtk.Label()
        title_lbl.set_markup(
            '<span size="x-large" weight="bold" foreground="#e6edf3">Installed Apps</span>'
        )
        hdr.pack_start(title_lbl, False, False, 0)

        box.pack_start(hdr, False, False, 0)

        # Search Entry
        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Search installed apps or packages...")
        self.search_entry.set_margin_start(20)
        self.search_entry.set_margin_end(20)
        self.search_entry.set_margin_bottom(16)
        self.search_entry.connect("search-changed", self._on_search_changed)
        box.pack_start(self.search_entry, False, False, 0)

        # Scrolled window with ListBox
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.set_margin_start(20)
        sw.set_margin_end(20)
        sw.set_margin_bottom(20)
        box.pack_start(sw, True, True, 0)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.listbox.get_style_context().add_class("mc-uninstaller-list")
        self.listbox.set_filter_func(self._filter_func)
        sw.add(self.listbox)

        self.show_all()

        # Load apps async
        threading.Thread(target=self._load_apps, daemon=True).start()

    def _on_search_changed(self, entry):
        self.listbox.invalidate_filter()

    def _filter_func(self, row):
        text = self.search_entry.get_text().lower()
        if not text:
            return True
        name = row.app_data["name"].lower()
        pkg = row.app_data["package"].lower()
        return text in name or text in pkg

    def _load_apps(self):
        """Load installed applications efficiently."""
        apps = []
        packages_seen = set()

        # Load .desktop files and their packages
        self._load_desktop_apps(apps, packages_seen)

        # Load Flatpak apps
        self._load_flatpak_apps(apps, packages_seen)

        apps.sort(key=lambda x: x["name"].lower())
        GLib.idle_add(self._populate_list, apps)

    def _load_desktop_apps(self, apps, packages_seen):
        """Load applications installed via APT."""
        try:
            result = subprocess.run(
                ["dpkg-query", "-S", "/usr/share/applications/*.desktop"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().splitlines():
                    if ": " in line:
                        parts = line.split(": ", 1)
                        # If multiple packages own it, take the first one
                        pkg = parts[0].split(",")[0].strip()
                        desktop_file = parts[1].strip()
                        
                        if pkg in packages_seen:
                            continue

                        app_data = self._parse_desktop_file(desktop_file, pkg)
                        if app_data:
                            apps.append(app_data)
                            packages_seen.add(pkg)
        except (subprocess.SubprocessError, subprocess.TimeoutExpired):
            pass

    def _load_flatpak_apps(self, apps, packages_seen):
        """Load Flatpak applications."""
        try:
            result = subprocess.run(
                ["flatpak", "list", "--app", "--columns=name,application"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().splitlines():
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        name, pkg = parts[0].strip(), parts[1].strip()
                        if pkg not in packages_seen:
                            apps.append(
                                {
                                    "name": name,
                                    "icon": pkg,
                                    "package": pkg,
                                    "is_flatpak": True,
                                }
                            )
                            packages_seen.add(pkg)
        except (subprocess.SubprocessError, subprocess.TimeoutExpired):
            pass

    def _parse_desktop_file(self, path, package):
        """Parse a .desktop file efficiently."""
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                name = package
                icon = "application-x-executable"
                in_desktop_entry = False

                for line in f:
                    line = line.strip()
                    if line == "[Desktop Entry]":
                        in_desktop_entry = True
                    elif line.startswith("[") and line != "[Desktop Entry]":
                        in_desktop_entry = False
                    elif in_desktop_entry:
                        if line.startswith("Name="):
                            name = line[5:]
                        elif line.startswith("Icon="):
                            icon = line[5:]

                return {
                    "name": name,
                    "icon": icon,
                    "package": package,
                    "is_flatpak": "flatpak" in path,
                }
        except (OSError, UnicodeDecodeError):
            return None

    def _populate_list(self, apps):
        for app in apps:
            row = Gtk.ListBoxRow()
            row.app_data = app
            row.get_style_context().add_class("mc-uninstaller-row")

            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            hbox.set_margin_top(8)
            hbox.set_margin_bottom(8)
            hbox.set_margin_start(12)
            hbox.set_margin_end(12)

            img = Gtk.Image()
            icon_name = app["icon"]
            if icon_name and "/" in icon_name and os.path.exists(icon_name):
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                        icon_name, 32, 32, True
                    )
                    img.set_from_pixbuf(pixbuf)
                except Exception:
                    img.set_from_icon_name("application-x-executable", Gtk.IconSize.DND)
            else:
                img.set_from_icon_name(icon_name, Gtk.IconSize.DND)
            img.set_pixel_size(32)
            hbox.pack_start(img, False, False, 0)

            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            name_lbl = Gtk.Label(label=app["name"])
            name_lbl.set_halign(Gtk.Align.START)
            name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            name_lbl.get_style_context().add_class("mc-uninstaller-name")

            pkg_lbl = Gtk.Label(
                label=app["package"] + (" (Flatpak)" if app["is_flatpak"] else "")
            )
            pkg_lbl.set_halign(Gtk.Align.START)
            pkg_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            pkg_lbl.get_style_context().add_class("mc-uninstaller-pkg")

            vbox.pack_start(name_lbl, False, False, 0)
            vbox.pack_start(pkg_lbl, False, False, 0)
            hbox.pack_start(vbox, True, True, 0)

            btn = Gtk.Button(label="Uninstall")
            btn.get_style_context().add_class("mc-uninstall-btn")
            btn.set_valign(Gtk.Align.CENTER)
            btn.connect("clicked", self._on_uninstall_clicked, app, row)
            hbox.pack_end(btn, False, False, 0)

            row.add(hbox)
            self.listbox.add(row)

        self.listbox.show_all()

    def _on_uninstall_clicked(self, btn, app, row):
        dlg = Gtk.MessageDialog(
            transient_for=self,
            flags=Gtk.DialogFlags.MODAL,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.YES_NO,
            text=f"Uninstall {app['name']}?",
        )
        dlg.format_secondary_text(f"This will remove the package '{app['package']}'.")
        resp = dlg.run()
        dlg.destroy()

        if resp == Gtk.ResponseType.YES:
            if app["is_flatpak"]:
                cmd = f"flatpak uninstall -y {app['package']}"
            else:
                cmd = f"apt remove --purge -y {app['package']} && apt autoremove -y"

            self.parent_app._run_command(cmd, True, f"Uninstall {app['name']}")
            self.destroy()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Entry Point
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def main():
    win = QuickCmdWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    sys.exit(main())
