"""Brang OS TUI - Boot, login and manual screens.

Text User Interface counterpart of reference/brang.py.
Run with:  python brang.py
"""

import os
import subprocess
import sys

from brang_tui import config, ui


def admin_wallpaper_def():
    """Placeholder from the reference, fired once when Start is selected."""
    print("Admin wallpaper function fired!")


def show_help():
    ui.clear()
    ui.header("Help", "How to use the Brang OS TUI")
    ui.show_lines([
        "Type a number or command and press Enter to select a menu item.",
        "Commands available at every menu: help, quit.",
        "",
        "Flow: log in as Admin -> Start / Manual / Back.",
        "Start opens the Brang OS desktop TUI in this terminal.",
        "",
        config.TUI_CONTROL_NOTE,
        "",
        "Manual text from the original Brang OS:",
    ])
    ui.show_lines(config.MANUAL_TEXT)
    ui.pause()


def login_screen():
    choice = ui.menu(
        "log in",
        "Select an account to enter Brang OS.",
        [
            ui.MenuItem("1", "Admin", "log in as the administrator"),
            ui.MenuItem("2", "Quit", "exit Brang OS"),
        ],
        prompt="Select account",
    )
    if choice == "help":
        show_help()
        return "login"
    if choice in ("1", "admin", "a"):
        return "admin"
    if choice in ("2", "q", "quit", "exit"):
        return "quit"
    ui.notice("Unknown option. Choose 1 (Admin) or 2 (Quit).", "warn")
    ui.pause()
    return "login"


def admin_screen():
    choice = ui.menu(
        "Admin Menu",
        "User: Admin | Ready to boot the desktop.",
        [
            ui.MenuItem("1", "Start", "launch the Brang OS desktop"),
            ui.MenuItem("2", "Manual", "read the Brang OS manual"),
            ui.MenuItem("3", "Back", "return to log in"),
        ],
        prompt="Select action",
    )
    if choice == "help":
        show_help()
        return "admin"
    if choice in ("1", "start", "s"):
        return "start"
    if choice in ("2", "manual", "m"):
        return "manual"
    if choice in ("3", "back", "b"):
        return "login"
    if choice in ("q", "quit", "exit"):
        return "quit"
    ui.notice("Unknown option. Choose 1, 2, or 3.", "warn")
    ui.pause()
    return "admin"


def manual_screen():
    ui.clear()
    ui.header("Manual", "Brang OS user guide")
    ui.show_lines(config.MANUAL_TEXT)
    print()
    ui.show_lines([config.TUI_CONTROL_NOTE])
    print()
    print("  [1] Back   (return to Admin Menu)")
    choice = ui.ask("Choose an option: ")
    if choice == "help":
        show_help()
        return "manual"
    if choice in ("1", "back", "b", ""):
        return "admin"
    ui.notice("Unknown option. Press 1 to go back.", "warn")
    ui.pause()
    return "manual"


def start_desktop():
    """Fire the reference hook once, spawn the desktop TUI, then exit."""
    admin_wallpaper_def()
    script_dir = config.DESKTOP_DIR
    desktop_script = os.path.join(script_dir, "brangdesktop.py")
    ui.clear()
    ui.header("Starting Brang OS", "Handing off to the desktop TUI")
    ui.notice("Launching brangdesktop.py ...", "ok")
    subprocess.Popen([sys.executable, desktop_script], cwd=script_dir)
    return "quit"


def main():
    config.enable_ansi()
    config.apply_environment()
    state = "login"
    while True:
        try:
            if state == "login":
                state = login_screen()
            elif state == "admin":
                state = admin_screen()
            elif state == "manual":
                state = manual_screen()
            elif state == "start":
                state = start_desktop()
            elif state == "quit":
                print("\nGoodbye from Brang OS!")
                break
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye from Brang OS!")
            break


if __name__ == "__main__":
    main()
