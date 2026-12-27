"""Catalog fetching, caching and throttled app downloads.

Mirrors reference/brangdesktop.py's 24-hour cache, offline fallback and 3 KB/s
download cap, with a terminal progress bar instead of a Pygame modal.
"""

import os
import sys
import time
import urllib.request

from . import config, ui

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def fetch_catalog_from_github(settings=None):
    """Fetch store app data, applying a 24-hour local cache strategy."""
    s = settings or config.load_settings()

    # 1. Attempt reading from the 24-hour local cache folder.
    if s["use_catalog_cache"] and os.path.exists(config.CACHE_FILE):
        file_age_seconds = time.time() - os.path.getmtime(config.CACHE_FILE)
        if file_age_seconds < config.CACHE_TTL_SECONDS:
            ui.notice("Loading store catalog from local 24-hour cache...", settings=s)
            try:
                with open(config.CACHE_FILE, "r", encoding="utf-8") as f:
                    raw_data = f.read()
                return [line.replace("\r", "").strip() for line in raw_data.splitlines() if line.strip()]
            except OSError as e:
                ui.notice(f"Failed reading local cache file: {e}", "warn", s)

    # 2. Cache is expired or missing -> fetch fresh data from GitHub.
    try:
        ui.notice("Cache expired/missing. Contacting GitHub to fetch catalog...", settings=s)
        bypass_url = f"{config.CATALOG_URL}?t={int(time.time())}"
        req = urllib.request.Request(bypass_url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as response:
            raw_data = response.read().decode("utf-8")
        if s["use_catalog_cache"]:
            try:
                config.ensure_dirs()
                with open(config.CACHE_FILE, "w", encoding="utf-8") as f:
                    f.write(raw_data)
            except OSError as e:
                ui.notice(f"Could not save updated catalog to local cache folder: {e}", "warn", s)
        return [line.replace("\r", "").strip() for line in raw_data.splitlines() if line.strip()]
    except Exception as e:
        ui.notice(f"Failed to reach GitHub catalog: {e}", "warn", s)

        # Network failsafe: use expired cache data if available.
        if s["use_catalog_cache"] and os.path.exists(config.CACHE_FILE):
            ui.notice("Network offline. Booting older expired local cache file data.", "warn", s)
            try:
                with open(config.CACHE_FILE, "r", encoding="utf-8") as f:
                    raw_data = f.read()
                return [line.replace("\r", "").strip() for line in raw_data.splitlines() if line.strip()]
            except OSError:
                pass
        return []


def catalog_line_to_name(line):
    """Turn one catalog row into a safe app name, or None if it must be skipped."""
    name = line.split(",", 1)[0].strip() if "," in line else line.strip()
    if name.lower() == config.STORE_NAME.lower() or not config.APP_NAME_PATTERN.fullmatch(name):
        return None
    return name


def parse_catalog_list(settings=None):
    """Format catalog rows into a deduplicated list of safe app names."""
    parsed_apps = []
    for line in fetch_catalog_from_github(settings):
        name = catalog_line_to_name(line)
        if name and name not in parsed_apps:
            parsed_apps.append(name)
    return parsed_apps


def download_app_with_ui(app_name, settings=None):
    """Download a script from GitHub, capped at 3 KB/s, with a progress bar."""
    s = settings or config.load_settings()
    if not config.APP_NAME_PATTERN.fullmatch(app_name):
        ui.notice(f"Invalid app name: {app_name!r}", "error", s)
        return False

    target_url = f"{config.FILES_BASE_URL}/{app_name}.py?t={int(time.time())}"
    req = urllib.request.Request(target_url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            content_length = response.getheader("Content-Length")
            total_size = int(content_length) if content_length else None
            config.ensure_dirs()
            local_filename = os.path.join(config.APPS_DIR, f"{app_name}.py")

            downloaded_size = 0
            chunks = []
            start_time = time.time()

            print(f"\n  Downloading: {app_name}  (speed restricted to 3 KB/s)")
            while True:
                chunk = response.read(config.DOWNLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                chunks.append(chunk)
                downloaded_size += len(chunk)

                expected_time = downloaded_size / config.DOWNLOAD_RATE_LIMIT
                elapsed_time = time.time() - start_time
                sleep_needed = expected_time - elapsed_time
                if sleep_needed > 0:
                    time.sleep(sleep_needed)

                bar = ui.progress_bar(downloaded_size, total_size)
                sys.stdout.write("\r  " + bar + f"  {downloaded_size} bytes")
                sys.stdout.flush()
            print()

            with open(local_filename, "wb") as f:
                for c in chunks:
                    f.write(c)
            ui.notice(f"Successfully completed restricted download for {app_name}", "ok", s)
            return True
    except Exception as e:
        print()
        ui.notice(f"Script failed to install: {e}", "error", s)
        return False
