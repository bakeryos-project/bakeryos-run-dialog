import os

import gi

gi.require_version("GLib", "2.0")
from gi.repository import GLib

HISTORY_LIMIT = 20


def history_path():
    return os.path.join(
        GLib.get_user_data_dir(), "bakeryos-run-dialog", "history.txt"
    )


def load_history(path=None):
    path = path or history_path()
    try:
        with open(path, encoding="utf-8") as handle:
            return [line.strip() for line in handle if line.strip()]
    except OSError:
        return []


def save_history(entries, path=None):
    path = path or history_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(entry + "\n")


def add_entry(entries, command, limit=HISTORY_LIMIT):
    command = command.strip()
    if not command:
        return list(entries)
    rest = [entry for entry in entries if entry != command]
    return [command, *rest][:limit]
