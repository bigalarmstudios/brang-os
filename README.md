# Brang OS — Text User Interface (TUI)

A menu-driven, terminal version of Brang OS, built with the Python standard
library only. It reproduces the original `reference/brang.py` and
`reference/brangdesktop.py` flows while replacing mouse/cursor interaction
with numbered menus and typed commands.

## Run

```powershell
cd "path\to\brang_os"
python brang.py
```

On Windows you can also double-click `start_brang_os.bat`.

`brang.py` shows the log in / Admin / Manual / Start screens. Choosing **Start**
launches `brangdesktop.py` in the terminal, just like the original launched the
graphical desktop.

You can also open the desktop directly:

```powershell
python brangdesktop.py
```

No third-party packages are required (Python 3.8+).

## Using the interface

- Type the number of a menu item and press **Enter**.
- Many items also accept short commands, e.g. `start`, `manual`, `back`,
  `settings`, `refresh`, `quit`.
- `help` shows guidance on any screen; `quit` (or Ctrl+C) exits cleanly.

## Screens

1. **Log in -> Admin Menu**: `Start`, `Manual`, `Back` (exact manual text from
   the original is preserved).
2. **Desktop**: installed apps as a numbered menu, plus Settings, Refresh
   catalog, Help and Quit.
3. **Big Alarm Store**: browse the GitHub catalog (24-hour local cache with
   offline fallback), then `Get App`, `Reinstall`, or `Uninstall`. Downloads
   are throttled to 3 KB/s with an ASCII progress bar.
4. **Settings**: theme (`classic`, `night`, `forest`, `plain`), cursor size
   (20-80, used by graphical Brang OS apps), catalog cache on/off. Saved to
   `programs/cache/brang_settings.json`.
5. **Active app host**: run TUI-native apps, or hand over to `fileExplorer`
   with `SAVE_AS_MODE` (the TUI equivalent of the original `exit_to_explorer`
   event).

## Files created at runtime

- `programs/installedApps/` — downloaded `<AppName>.py` scripts
- `programs/cache/catalog_cache.txt` — 24-hour catalog cache
- `programs/cache/app_handover.txt` — `AppName|path` handover requests
- `programs/cache/brang_settings.json` — preferences

`BRANG_OS_HOME` is set to this directory before any app is launched.

## Expanding the TUI

- **New screen**: add a state branch in `brangdesktop.py` and build it with
  `brang_tui.ui.menu()` / `header()` / `notice()`.
- **New TUI app**: place `<AppName>.py` in `programs/installedApps/` defining
  `run_tui(context)` (or `main()`) and optionally `load_file(path)`.
  `AppManager.inspect_app_file()` checks for these with `ast` before importing,
  so top-level Pygame setup never runs inside the terminal.
- **Graphical app**: any installed script without `run_tui`/`main` (or with
  Pygame `update`/`render` hooks) is launched as a separate Python process,
  keeping the TUI responsive. Downloads from the store are registered
  immediately, so they appear on the desktop and can be launched in the same
  CMD session without restarting.

See `AGENT.md` for the full architecture, parity map and handoff notes.
