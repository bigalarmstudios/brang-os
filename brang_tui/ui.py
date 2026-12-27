"""Small stdlib-only toolkit for drawing consistent menu-driven CLI screens.

Every screen uses the same header, menu layout, status messages and progress
bar so the interface stays predictable as new screens are added.
"""

import os
import textwrap
from dataclasses import dataclass

from . import config


@dataclass(frozen=True)
class MenuItem:
    key: str
    label: str
    hint: str = ""


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def horizontal(width=72, char="-"):
    return char * width


def header(title, subtitle="", settings=None):
    config.ensure_dirs()
    s = settings or config.load_settings()
    accent = config.color("accent", s)
    panel = config.color("panel", s)
    end = config.reset(s)
    print()
    print(panel + "+" + "-" * 70 + "+" + end)
    print(panel + "|" + end + " " + accent + config.APP_TITLE + end + " :: " + accent + title + end)
    if subtitle:
        print(panel + "|" + end + " " + subtitle)
    print(panel + "+" + "-" * 70 + "+" + end)
    print()


def notice(message, kind="info", settings=None):
    s = settings or config.load_settings()
    color_key = {"info": "accent", "ok": "accent", "warn": "warn", "error": "danger"}.get(kind, "accent")
    tag = {"info": "INFO", "ok": "OK", "warn": "WARN", "error": "ERROR"}.get(kind, "INFO")
    print(f"[{config.color(color_key, s)}{tag}{config.reset(s)}] {message}")


def show_lines(lines, width=76):
    """Print indented, line-wrapped text so long notes stay readable."""
    for text in lines:
        if text:
            print(textwrap.fill(text, width=width, initial_indent="  ", subsequent_indent="  "))
        else:
            print()


def ask(prompt):
    """Read a trimmed, lowercased answer; EOF/Ctrl+C propagate to main()."""
    return input(prompt).strip().lower()


def menu(title, subtitle, items, prompt="Choose an option", settings=None):
    """Render a keyed menu and return the raw lowercase answer."""
    clear()
    header(title, subtitle, settings)
    width = max((len(item.key) for item in items), default=1)
    accent = config.color("accent", settings)
    end = config.reset(settings)
    for item in items:
        key = item.key.rjust(width)
        suffix = f"  - {item.hint}" if item.hint else ""
        print(f"  [{accent}{key}{end}] {item.label}{suffix}")
    print()
    print(horizontal())
    print(f"  Commands: help | quit   ({prompt})")
    print(horizontal())
    return ask(f"{prompt}: ")


def confirm(message, default=False, settings=None):
    suffix = "[Y/n]" if default else "[y/N]"
    answer = ask(f"{message} {suffix}: ")
    if not answer:
        return default
    return answer in ("y", "yes")


def pause(message="Press Enter to continue..."):
    input("\n" + message)


def progress_bar(done, total, width=30):
    """Return a simple ASCII progress bar (used during throttled downloads)."""
    if total and total > 0:
        fraction = max(0.0, min(1.0, done / total))
        filled = int(width * fraction)
        return "[" + "#" * filled + "-" * (width - filled) + f"] {int(fraction * 100):3d}%"
    return "[" + "-" * width + "] --%"
