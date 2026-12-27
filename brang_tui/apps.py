"""Installed application state, launching and file handovers.

Two app contracts are supported so the TUI stays expandable:
  1. TUI-native app: define ``run_tui(context)`` (or ``main()``) in
     ``programs/installedApps/<Name>.py``. It is imported like the reference
     and run inside the terminal. ``load_file(path)`` is honoured if present.
  2. Graphical (Pygame) app: no ``run_tui``/``main``; it is started as a
     separate Python process so the terminal stays responsive. File
     handover arguments are passed as command-line arguments.

Top-level functions are inspected with ``ast`` before importing so merely
checking an app never executes Pygame setup code inside the TUI.
"""

import ast
import importlib.util
import os
import subprocess
import sys

from . import catalog, config, ui


def is_valid_app_name(name):
    return bool(config.APP_NAME_PATTERN.fullmatch(name or ""))


class AppManager:
    """Owns the installed-app list, the active TUI app and handover files."""

    def __init__(self, settings=None):
        self.settings = settings or config.load_settings()
        self.apps = self.initialize_apps_list()
        self.active_app = None
        self.active_app_name = None

    def initialize_apps_list(self):
        built_in_apps = [{"name": config.STORE_NAME, "installed": True}]
        for app_name in catalog.parse_catalog_list(self.settings):
            built_in_apps.append({
                "name": app_name,
                "installed": self.is_installed(app_name),
            })
        return built_in_apps

    def refresh_catalog(self):
        self.apps = self.initialize_apps_list()
        return self.apps

    def is_installed(self, name):
        return os.path.exists(os.path.join(config.APPS_DIR, f"{name}.py"))

    def check_installed_apps(self):
        """Keep application state synchronized with local files on disk."""
        if not os.path.exists(config.APPS_DIR):
            for app in self.apps:
                if app["name"] != config.STORE_NAME:
                    app["installed"] = False
            return

        installed_files = [
            f[:-3].lower() for f in os.listdir(config.APPS_DIR) if f.endswith(".py")
        ]
        for app in self.apps:
            if app["name"] == config.STORE_NAME:
                continue
            app["installed"] = app["name"].lower() in installed_files

    def installed_apps(self):
        self.check_installed_apps()
        return [app["name"] for app in self.apps if app["installed"]]

    def register_installed_app(self, name):
        """Make a just-downloaded app visible immediately in the same session."""
        if not is_valid_app_name(name) or name == config.STORE_NAME:
            return
        for app in self.apps:
            if app["name"] == name:
                app["installed"] = True
                return
        self.apps.append({"name": name, "installed": True})

    def uninstall_app(self, name):
        if not is_valid_app_name(name) or name == config.STORE_NAME:
            return False
        target_file = os.path.join(config.APPS_DIR, f"{name}.py")
        if os.path.exists(target_file):
            try:
                os.remove(target_file)
                self.check_installed_apps()
                return True
            except OSError as e:
                ui.notice(f"Failed to drop script: {e}", "error", self.settings)
        return False

    @staticmethod
    def inspect_app_file(path):
        """Read top-level function names without executing the app."""
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                tree = ast.parse(f.read(), filename=path)
        except (OSError, SyntaxError, UnicodeDecodeError):
            return set()
        return {
            node.name
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }

    def launch_app_by_name(self, app_name, argument=None):
        """Launch an installed app; returns 'tui', 'window', or False."""
        if not is_valid_app_name(app_name):
            ui.notice(f"Refused invalid app name: {app_name!r}", "error", self.settings)
            return False

        app_file_path = os.path.join(config.APPS_DIR, f"{app_name}.py")
        if not os.path.exists(app_file_path):
            ui.notice(
                f"The application '{app_name}' is not installed! "
                "Download it from the store first.",
                "error",
                self.settings,
            )
            return False

        functions = self.inspect_app_file(app_file_path)
        pygame_hooks = "update" in functions and "render" in functions
        if (not pygame_hooks) and ("run_tui" in functions or "main" in functions):
            try:
                module_name = f"brang_app_{app_name}"
                spec = importlib.util.spec_from_file_location(module_name, app_file_path)
                if spec is None or spec.loader is None:
                    raise ImportError("Could not create an import specification")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                if argument and hasattr(module, "load_file"):
                    module.load_file(argument)

                self.active_app = module
                self.active_app_name = app_name
                return "tui"
            except Exception as e:
                ui.notice(f"Error initializing app script: {e}", "error", self.settings)
                return False

        # Graphical / Pygame apps get their own process so the TUI stays usable.
        try:
            command = [sys.executable, app_file_path]
            if argument:
                command.append(argument)
            subprocess.Popen(command, cwd=config.DESKTOP_DIR, env=os.environ.copy())
            ui.notice(f"Launched {app_name} in a separate window.", "ok", self.settings)
            return "window"
        except Exception as e:
            ui.notice(f"Error launching {app_name}: {e}", "error", self.settings)
            return False

    def run_active_app(self):
        """Invoke the entry point of the active TUI app module."""
        if self.active_app is None:
            return
        entry = getattr(self.active_app, "run_tui", None) or getattr(self.active_app, "main", None)
        if entry is None:
            ui.notice("Active app has no run_tui()/main() entry point.", "warn", self.settings)
            return
        context = {
            "settings": self.settings,
            "apps_dir": config.APPS_DIR,
            "home": config.DESKTOP_DIR,
        }
        try:
            entry(context)
        except (EOFError, KeyboardInterrupt):
            ui.notice(f"Returned from {self.active_app_name}.", "info", self.settings)
        except Exception as e:
            ui.notice(f"App crashed during execution: {e}", "error", self.settings)

    def exit_active_app(self):
        self.active_app = None
        self.active_app_name = None

    def check_app_handover(self):
        """Consume programs/cache/app_handover.txt safely, like the reference."""
        if not os.path.exists(config.HANDOVER_FILE):
            return False
        try:
            with open(config.HANDOVER_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
            os.remove(config.HANDOVER_FILE)

            if "|" in content:
                target_app, file_argument = content.split("|", 1)
                files_dir = os.path.abspath(config.FILES_DIR)
                requested_file = os.path.abspath(file_argument)
                try:
                    inside_files = os.path.commonpath([files_dir, requested_file]) == files_dir
                except ValueError:
                    inside_files = False
                if is_valid_app_name(target_app) and inside_files:
                    return bool(self.launch_app_by_name(target_app, requested_file))
            ui.notice("Ignored an invalid app handover request.", "warn", self.settings)
        except OSError as e:
            ui.notice(f"Handover error: {e}", "error", self.settings)
        return False

    def handover_to_explorer(self, mode="SAVE_AS_MODE"):
        """TUI equivalent of the reference's exit_to_explorer USEREVENT."""
        ui.notice(f"Handover alert: swapping textEditor out for fileExplorer ({mode})...",
                  "info", self.settings)
        return bool(self.launch_app_by_name("fileExplorer", mode))
