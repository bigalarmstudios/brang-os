# AGENT.md — Brang OS TUI

## Current status (DONE — packaged as the `brang_os` GitHub repository)
- This folder is the TUI edition of Brang OS, stdlib-only (Python 3.8+).
- The companion app store repository is `brang_apps` (same layout as the
  original `brang-applications`: `catalougeAlone/catalogue.txt` + `appFiles/`).
- `brang_tui/config.py` points `CATALOG_URL` and `FILES_BASE_URL` at
  `bigalarmstudios/brang_apps` on `main`, so downloads are stdlib-only TUI apps.
- Remotes: `brang_os` -> `https://github.com/bigalarmstudios/brang_os.git`,
  `brang_apps` -> `https://github.com/bigalarmstudios/brang_apps.git`, both on
  branch `main`.
- Downloaded apps are registered immediately in the running session, so they
  appear on the desktop menu and launch without restarting CMD.
- Phase 2 changes in this repo:
- `AppManager.register_installed_app(name)` adds a freshly downloaded app to
  `self.apps` immediately, so `app_detail_screen` -> desktop shows and launches
  it in the same CMD session with no refresh or restart.
- `AppManager.launch_app_by_name()` now avoids importing Pygame apps that
  define both `update` and `render` (they go to a separate process instead).
- Reconstructed stdlib-only TUI apps live separately in `..\TUI apps`
  (7 apps; `musicPlayer` deferred). They are NOT wired into the store.

---
## Previous checkpoint (phase 2 planning)
Confirmed user decisions for phase 2:
- Store source: **keep GitHub remote** (unchanged catalog/URLs, 3 KB/s cap).
- Install target: **same as previous Brang OS** -> `TUI version/programs/installedApps`.
- `musicPlayer.py` (empty in reference): **ignore for now** (implement later).
- `TUI apps` is **separate** from `TUI version`: a standalone collection of
  stdlib-only TUI reconstructions of the reference apps, each exposing
  `run_tui(context=None)` (and `load_file(path)` where relevant), compatible
  with the `AppManager` app contract.
- Required fix in `TUI version`: after downloading from the Big Alarm Store,
  the app must appear immediately on the desktop menu and be launchable in
  the **same CMD session** (no restart).

---
## Paused note (previous checkpoint)
Phase 2 request: reconstruct the apps from `reference apps`
into `TUI apps`, so that downloading from the Big
Alarm Store makes the app immediately visible and launchable in the same session
(no CMD restart). Also verify compatibility, launching and functionality.

Inspection done so far (read-only):
- `reference apps/catalougeAlone/catalogue.txt` lists 7 apps:
  calculator 1.2, textEditor 1.4, imageViewer 3.0, paint 1.3,
  musicPlayer 1.0, clock 1.5, fileExplorer 2.9.
- `reference apps/appFiles/` has 8 files: those 7 plus `Settings.py` (1.0);
  `musicPlayer.py` is 0 bytes (empty/placeholder).
- All implemented reference apps are Pygame GUI apps with `update(events)` /
  `render(screen)` hooks, some with `load_file(path)`, tkinter dialogs, and
  handover signals via `programs/cache/app_handover.txt` and pygame USEREVENT.
- Existing TUI `AppManager` already supports in-session `run_tui(context)` /
  `main()` apps discovered via `ast`, plus `load_file(path)`; current desktop
  catalog/installed lists are only synced on refresh, so same-session visibility
  needs a fix after download.
- Questions sent to user about store source, install location, empty
  musicPlayer, and download speed cap before writing any new files.

---
## Previous phase status (DONE — phase 1 TUI)
- Working directory: this repository (`brang_os`)
- Reference (read-only, not published): `reference/brang.py`, `reference/brangdesktop.py`
- User decisions (confirmed):
  - Python **stdlib only** (no Rich, no Textual, no Pygame dependency for the TUI itself)
  - **Full parity** with the reference feature set
  - **Menu-driven CLI** style (like an agent/antigravity CLI: numbered menus, clear prompts, commands)
- Goal: user-friendly, easily understandable, easily expandable Text User Interface.

## Architecture
```
brang_os/
  AGENT.md            <- this status/handoff file
  README.md           <- short user guide
  brang.py            <- TUI boot: log in -> Admin menu -> Start / Manual / Back
  brangdesktop.py     <- TUI desktop, Big Alarm Store, Settings, app host
  brang_tui/
    __init__.py
    config.py         <- paths, URLs, settings JSON, themes, ANSI helper, constants
    ui.py             <- stdlib menu/header/prompt/progress-bar toolkit
    catalog.py        <- 24h catalog cache, GitHub fetch, 3 KB/s throttled download
    apps.py           <- installed state, app launching (TUI + GUI contracts), handover
```
Runtime folders created automatically (matching the reference):
`programs/installedApps`, `programs/cache/catalog_cache.txt`, `programs/cache/app_handover.txt`, `programs/cache/brang_settings.json`, plus `files/` for handover targets.

## Parity map (reference -> TUI)
| Reference (`brang.py`) | TUI (`brang.py`) |
|---|---|
| Login screen with red Admin box | `[1] Admin` login menu |
| Admin screen: start / manual / back | Admin Menu `[1] Start [2] Manual [3] Back` |
| `admin_wallpaper_def()` on Start | same function, called once on Start |
| Manual text + back button | Manual screen with exact original lines + `[1] Back` |
| Spawn `brangdesktop.py`, exit login script | `subprocess.Popen` of `brangdesktop.py`, then exit |

| Reference (`brangdesktop.py`) | TUI (`brangdesktop.py` + `brang_tui/`) |
|---|---|
| Pygame cursor square / mouse clicks | Numbered menus + typed commands |
| Themes classic/night/forest + settings JSON | Same JSON keys + themes, plus `plain` (no ANSI) |
| 24h catalog cache + GitHub fallback | `catalog.py` keeps TTL, bypass URL, expired-cache fallback |
| 3 KB/s download with Pygame progress modal | `catalog.download_app_with_ui()` with `progress_bar()` |
| Big Alarm Store Get / Reinstall / Uninstall | Store app list -> app detail menu with those actions |
| `launch_app_by_name` / `load_file` / handover file | `AppManager` with same validation + safe `ast` capability check |
| `exit_to_explorer` USEREVENT | `Hand over to fileExplorer (SAVE_AS_MODE)` menu item |
| Pygame app `update()`/`render()` + Exit button | TUI app host (`run_tui`/`main`); GUI apps spawn in a separate window |

## Expandability notes for future work
- Add a new screen by adding a state branch in `brangdesktop.py` and a `ui.menu()` call.
- Add a TUI-native app by defining `run_tui(context)` (optional `load_file(path)`) in `programs/installedApps/<Name>.py`; `AppManager.inspect_app_file()` detects it via `ast` without executing top-level code.
- Graphical/Pygame apps (no `run_tui`/`main`) are started with `subprocess.Popen` so the terminal remains usable; pass file handover arguments as CLI args.
- Keep ALL code inside this repository; `reference/` is not published.

## Verification performed
- `python -m py_compile` passed on all six `.py` files (ANSI colors work in Windows console).
- Boot flow tested with piped input: Admin -> Manual -> Back -> Back -> Quit.
- Start handoff tested: `admin_wallpaper_def()` printed once, `brangdesktop.py` spawned and rendered the desktop.
- Desktop flow tested: Store -> app detail -> Back, Settings -> theme change (`night`) saved and applied live, Help, Quit.
- Store download tested end-to-end: fetched `calculator` (8337 bytes) with 3 KB/s throttled progress bar, then uninstalled with confirmation.
- Real GitHub catalog fetched (8 apps: calculator, textEditor, imageViewer, paint, musicPlayer, clock, fileExplorer, Settings) and cached.
- TUI app contract tested with a synthetic `SmokeTest.py` (`run_tui` + `load_file` called via `AppManager`); BOM-tolerant `ast` inspection verified.
- Test-created runtime files (`__pycache__`, settings, cache, temp app) were removed so the delivered directory is clean; the app recreates all runtime folders automatically.

## How to continue
- Run `python brang.py` from this folder, or `python brangdesktop.py` directly.
- `reference/` and `reference apps/` are not part of this repository.
