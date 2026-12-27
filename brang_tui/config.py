"""Shared configuration for the Brang OS Text User Interface.

Everything that describes *where* Brang OS lives, *what* the remote catalog
URLs are, and *how* preferences are stored is collected here. Keeping these
values in one module makes adding new screens or app contracts straightforward.
"""

import json
import os
import re
import sys

APP_TITLE = "Brang OS"
STORE_NAME = "Big Alarm Store"

# Exact wording from the reference manual, plus a TUI control note for Help.
MANUAL_TEXT = [
    "Welcome to the Brang OS!",
    "- use your mouse to control your square.",
    "- use your left mouse button on top of buttons to select them.",
    "- The rest is self-explanatory.",
    "website: https://bigalarmstudios.com",
    "WARNING! If you paid for this, you were scammed. This is free.",
]
TUI_CONTROL_NOTE = (
    "In this TUI, type the number of a menu item (or its command name) and "
    "press Enter. 'help' shows available commands, 'quit' exits."
)

if getattr(sys, "frozen", False):
    # Running inside a compiled executable (.exe)
    DESKTOP_DIR = os.path.dirname(sys.executable)
else:
    # brang.py / brangdesktop.py sit one directory above this package.
    DESKTOP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PROGRAMS_DIR = os.path.join(DESKTOP_DIR, "programs")
APPS_DIR = os.path.join(PROGRAMS_DIR, "installedApps")
CACHE_DIR = os.path.join(PROGRAMS_DIR, "cache")
CACHE_FILE = os.path.join(CACHE_DIR, "catalog_cache.txt")
HANDOVER_FILE = os.path.join(CACHE_DIR, "app_handover.txt")
SETTINGS_FILE = os.path.join(CACHE_DIR, "brang_settings.json")
FILES_DIR = os.path.join(DESKTOP_DIR, "files")

CATALOG_URL = (
    "https://raw.githubusercontent.com/bigalarmstudios/brang_apps/"
    "main/catalougeAlone/catalogue.txt"
)
FILES_BASE_URL = (
    "https://raw.githubusercontent.com/bigalarmstudios/brang_apps/"
    "main/appFiles"
)
APP_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

CACHE_TTL_SECONDS = 86400          # 24 hours, matching the reference
DOWNLOAD_RATE_LIMIT = 3072         # 3 KB/s cap, matching the reference
DOWNLOAD_CHUNK_SIZE = 512          # small chunks for smooth progress
CURSOR_SIZE_MIN = 20
CURSOR_SIZE_MAX = 80

DEFAULT_SETTINGS = {
    "theme": "classic",
    "cursor_size": 50,
    "use_catalog_cache": True,
}

THEMES = {
    "classic": {
        "label": "Classic blue",
        "desktop": "blue", "panel": "cyan", "accent": "green",
        "warn": "yellow", "danger": "red",
    },
    "night": {
        "label": "Night",
        "desktop": "blue", "panel": "cyan", "accent": "cyan",
        "warn": "yellow", "danger": "red",
    },
    "forest": {
        "label": "Forest",
        "desktop": "green", "panel": "green", "accent": "green",
        "warn": "yellow", "danger": "red",
    },
    "plain": {
        "label": "Plain (no colors)",
        "desktop": None, "panel": None, "accent": None,
        "warn": None, "danger": None,
    },
}

ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "red": "\033[31m", "green": "\033[32m", "yellow": "\033[33m",
    "blue": "\033[34m", "cyan": "\033[36m", "white": "\033[37m",
}

ENABLE_ANSI = False


def enable_ansi():
    """Turn on virtual terminal colors on Windows consoles; harmless elsewhere."""
    global ENABLE_ANSI
    if sys.platform == "win32":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                # ENABLE_VIRTUAL_TERMINAL_PROCESSING
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            ENABLE_ANSI = False
            return False
    ENABLE_ANSI = True
    return True


def color(code, settings=None):
    """Return an ANSI escape sequence for ``code``, or '' when disabled/plain."""
    if not ENABLE_ANSI or not code:
        return ""
    current = settings or load_settings()
    theme = THEMES.get(current.get("theme", "classic"), THEMES["classic"])
    if code in ("desktop", "panel", "accent", "warn", "danger"):
        code = theme.get(code)
        if not code:
            return ""
    return ANSI.get(code, "")


def reset(settings=None):
    return color("reset", settings)


def ensure_dirs():
    """Failsafe: ensure necessary operational folders exist."""
    os.makedirs(APPS_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)


def apply_environment():
    """Prepare folders and expose BRANG_OS_HOME exactly like the reference."""
    ensure_dirs()
    os.environ["BRANG_OS_HOME"] = DESKTOP_DIR


def load_settings():
    """Load and validate local preferences (same keys as the reference)."""
    settings = DEFAULT_SETTINGS.copy()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8-sig") as file:
            stored = json.load(file)
        if isinstance(stored, dict):
            settings.update(stored)
    except (OSError, ValueError, TypeError):
        pass

    if settings["theme"] not in THEMES:
        settings["theme"] = DEFAULT_SETTINGS["theme"]
    try:
        settings["cursor_size"] = max(
            CURSOR_SIZE_MIN, min(CURSOR_SIZE_MAX, int(settings["cursor_size"]))
        )
    except (TypeError, ValueError):
        settings["cursor_size"] = DEFAULT_SETTINGS["cursor_size"]
    settings["use_catalog_cache"] = bool(settings["use_catalog_cache"])
    return settings


def save_settings(settings):
    ensure_dirs()
    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2)
