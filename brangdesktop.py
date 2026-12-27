"""Brang OS TUI - Desktop, Big Alarm Store and application host.

Text User Interface counterpart of reference/brangdesktop.py.
Run with:  python brangdesktop.py
(or select Start in brang.py, matching the reference's boot flow).
"""

from brang_tui import apps, catalog, config, ui


def show_help(settings):
    ui.clear()
    ui.header("Help", "Brang OS Desktop TUI")
    ui.show_lines([
        config.TUI_CONTROL_NOTE,
        "",
        "Desktop: pick an installed app, change Settings, Refresh the catalog, or Quit.",
        "Big Alarm Store: browse catalog apps and Get / Reinstall / Uninstall them.",
        "Downloads are capped at 3 KB/s, exactly like the graphical version.",
        "Settings are saved in programs/cache/brang_settings.json.",
        "Catalog cache lives in programs/cache/catalog_cache.txt (24 hours).",
        "App handovers use programs/cache/app_handover.txt ('AppName|path').",
        "",
        "Manual (from the original Brang OS):",
    ])
    ui.show_lines(config.MANUAL_TEXT)
    ui.pause()


def settings_screen(settings):
    """View and edit the same settings keys used by the reference."""
    while True:
        cache_state = "On" if settings["use_catalog_cache"] else "Off"
        choice = ui.menu(
            "Settings",
            f"Theme: {settings['theme']} | Cursor size: {settings['cursor_size']} | Catalog cache: {cache_state}",
            [
                ui.MenuItem("1", "Theme", ", ".join(config.THEMES.keys())),
                ui.MenuItem("2", "Cursor size", f"{config.CURSOR_SIZE_MIN}-{config.CURSOR_SIZE_MAX}; used by graphical apps"),
                ui.MenuItem("3", "Catalog cache", "24-hour cache for the store catalog"),
                ui.MenuItem("4", "Back", "return to desktop"),
            ],
            prompt="Settings",
            settings=settings,
        )
        if choice == "help":
            show_help(settings)
            continue
        if choice in ("1", "theme", "t"):
            names = list(config.THEMES.keys())
            print("\n  Themes:")
            for index, name in enumerate(names, 1):
                print(f"    [{index}] {name} - {config.THEMES[name]['label']}")
            answer = ui.ask("Choose a theme: ")
            if answer.isdigit() and 1 <= int(answer) <= len(names):
                settings["theme"] = names[int(answer) - 1]
                config.save_settings(settings)
                ui.notice(f"Theme set to {settings['theme']}.", "ok", settings)
            else:
                ui.notice("Invalid selection.", "warn", settings)
            ui.pause()
            continue
        if choice in ("2", "cursor", "c"):
            answer = ui.ask(
                f"Cursor size ({config.CURSOR_SIZE_MIN}-{config.CURSOR_SIZE_MAX}) "
                f"[{settings['cursor_size']}]: "
            )
            if not answer:
                ui.notice("Kept current value.", "info", settings)
            else:
                try:
                    value = int(answer)
                except ValueError:
                    ui.notice("Please enter a number.", "warn", settings)
                    ui.pause()
                    continue
                if config.CURSOR_SIZE_MIN <= value <= config.CURSOR_SIZE_MAX:
                    settings["cursor_size"] = value
                    config.save_settings(settings)
                    ui.notice(f"Cursor size set to {value}.", "ok", settings)
                else:
                    ui.notice(
                        f"Enter a value between {config.CURSOR_SIZE_MIN} and {config.CURSOR_SIZE_MAX}.",
                        "warn", settings,
                    )
            ui.pause()
            continue
        if choice in ("3", "cache", "catalog cache"):
            settings["use_catalog_cache"] = not settings["use_catalog_cache"]
            config.save_settings(settings)
            ui.notice(f"Catalog cache is now {'On' if settings['use_catalog_cache'] else 'Off'}.",
                      "ok", settings)
            ui.pause()
            continue
        if choice in ("4", "back", "b", "", "q", "quit", "exit"):
            return
        ui.notice("Unknown option.", "warn", settings)
        ui.pause()


def desktop_screen(manager, settings):
    """Main desktop: installed app icons become numbered menu entries."""
    names = manager.installed_apps()
    items = [
        ui.MenuItem(str(index), name,
                    "open store" if name == config.STORE_NAME else "launch app")
        for index, name in enumerate(names, 1)
    ]
    app_count = len(items)
    items.extend([
        ui.MenuItem("s", "Settings", "theme, cursor size, cache"),
        ui.MenuItem("r", "Refresh catalog", "check GitHub for apps"),
        ui.MenuItem("h", "Help", "commands and manual"),
        ui.MenuItem("q", "Quit", "exit Brang OS"),
    ])
    choice = ui.menu(
        "Desktop",
        f"User: Admin | Theme: {settings['theme']} | Installed apps: {app_count}",
        items,
        prompt="Launch app or command",
        settings=settings,
    )
    if choice == "help":
        show_help(settings)
        return "desktop"
    if choice in ("q", "quit", "exit"):
        return "quit"
    if choice in ("s", "settings"):
        return "settings"
    if choice in ("r", "refresh"):
        manager.refresh_catalog()
        ui.notice(f"Catalog refreshed: {len(manager.apps)} apps available.", "ok", settings)
        ui.pause()
        return "desktop"
    if choice in ("h", "?"):
        show_help(settings)
        return "desktop"

    name = None
    if choice.isdigit() and 1 <= int(choice) <= app_count:
        name = names[int(choice) - 1]
    else:
        for candidate in names:
            if choice == candidate.lower():
                name = candidate
                break
    if name is None:
        ui.notice("Unknown option. Pick a number from the list or type 'help'.", "warn", settings)
        ui.pause()
        return "desktop"

    if name == config.STORE_NAME:
        return "store"
    if manager.launch_app_by_name(name) == "tui":
        return "active_app"
    ui.pause()
    return "desktop"


def app_detail_screen(manager, settings, name):
    """Get / Reinstall / Uninstall actions for one catalog app."""
    installed = manager.is_installed(name)
    while True:
        items = []
        if installed:
            items.append(ui.MenuItem("1", "Reinstall", "download a fresh copy"))
            items.append(ui.MenuItem("2", "Uninstall", "remove the local app script"))
        else:
            items.append(ui.MenuItem("1", "Get App", "download and install"))
        items.append(ui.MenuItem("b", "Back", "return to store"))

        choice = ui.menu(
            f"App: {name}",
            f"Status: {'Installed' if installed else 'Not installed'}",
            items,
            prompt="Choose action",
            settings=settings,
        )
        if choice == "help":
            show_help(settings)
            continue
        if choice in ("1", "get", "reinstall", "g", "r"):
            action = "reinstall" if installed else "install"
            ui.notice(f"Starting {action} for {name}...", "info", settings)
            if catalog.download_app_with_ui(name, settings):
                manager.register_installed_app(name)
                installed = True
            ui.pause()
            continue
        if installed and choice in ("2", "uninstall", "u"):
            if ui.confirm(f"Uninstall {name}?", default=False, settings=settings):
                if manager.uninstall_app(name):
                    ui.notice(f"Uninstalled application asset: {name}", "ok", settings)
                    installed = False
                else:
                    ui.notice(f"Could not remove {name}.", "error", settings)
            ui.pause()
            continue
        if choice in ("b", "back", ""):
            return "store"
        ui.notice("Unknown option.", "warn", settings)
        ui.pause()


def store_screen(manager, settings):
    """Big Alarm Store: catalog browser with refresh (reopen) and Back."""
    manager.check_installed_apps()
    catalog_names = [app["name"] for app in manager.apps if app["name"] != config.STORE_NAME]
    items = [
        ui.MenuItem("1", "Back", "return to desktop"),
        ui.MenuItem("2", "Refresh catalog", "reopen / reload store catalog"),
    ]
    for index, name in enumerate(catalog_names, 3):
        items.append(ui.MenuItem(
            str(index), name,
            "Installed" if manager.is_installed(name) else "Not installed",
        ))
    choice = ui.menu(
        config.STORE_NAME,
        f"{len(catalog_names)} catalog apps | Downloads capped at 3 KB/s",
        items,
        prompt="Select app or action",
        settings=settings,
    )
    if choice == "help":
        show_help(settings)
        return "store"
    if choice in ("1", "back", "b"):
        return "desktop"
    if choice in ("2", "refresh", "reopen"):
        manager.refresh_catalog()
        ui.notice("Store catalog refreshed.", "ok", settings)
        ui.pause()
        return "store"
    if choice in ("q", "quit", "exit"):
        return "quit"

    name = None
    if choice.isdigit() and 3 <= int(choice) < 3 + len(catalog_names):
        name = catalog_names[int(choice) - 3]
    else:
        for candidate in catalog_names:
            if choice == candidate.lower():
                name = candidate
                break
    if name is None:
        ui.notice("Unknown option.", "warn", settings)
        ui.pause()
        return "store"
    return app_detail_screen(manager, settings, name)


def active_app_screen(manager, settings):
    """Host for a TUI-native app module, with Exit and file handover."""
    name = manager.active_app_name or "App"
    while True:
        choice = ui.menu(
            f"Running: {name}",
            "TUI app host | Type 'exit' to return to the desktop",
            [
                ui.MenuItem("1", "Run app", "start the TUI application"),
                ui.MenuItem("2", "Hand over to fileExplorer", "SAVE_AS_MODE handover"),
                ui.MenuItem("3", "Exit", "return to desktop"),
            ],
            prompt="Choose action",
            settings=settings,
        )
        if choice == "help":
            show_help(settings)
            continue
        if choice in ("1", "run", "r"):
            manager.run_active_app()
            ui.pause("Press Enter to return to the app menu...")
            continue
        if choice in ("2", "handover", "h"):
            manager.handover_to_explorer()
            ui.pause()
            continue
        if choice in ("3", "exit", "e", "back", "q", "quit"):
            manager.exit_active_app()
            return "desktop"
        ui.notice("Unknown option.", "warn", settings)
        ui.pause()


def main():
    config.enable_ansi()
    config.apply_environment()
    settings = config.load_settings()
    manager = apps.AppManager(settings)
    state = "desktop"
    while True:
        try:
            # Check handover files on every loop iteration, like the reference.
            if manager.check_app_handover() and manager.active_app is not None:
                state = "active_app"

            if state == "desktop":
                state = desktop_screen(manager, settings)
            elif state == "store":
                state = store_screen(manager, settings)
            elif state == "settings":
                settings_screen(settings)
                state = "desktop"
            elif state == "active_app":
                state = active_app_screen(manager, settings)
            elif state == "quit":
                print("\nGoodbye from Brang OS!")
                break
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye from Brang OS!")
            break


if __name__ == "__main__":
    main()
