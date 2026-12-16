import argparse
import gettext
import os
import sys

import gi

gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gio, GLib

from . import APP_ID, __version__
from .runner import RunError, collect_apps, describe, resolve
from .window import RunDialogWindow

_ = gettext.gettext

gettext.bindtextdomain("bakeryos-run-dialog", None)
gettext.textdomain("bakeryos-run-dialog")


class RunDialogApplication(Adw.Application):
    def __init__(self, prefill=""):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self._window = None
        self._prefill = prefill

    def do_command_line(self, command_line):
        argv = list(command_line.get_arguments())
        if argv and (
            "bakeryos-run-dialog" in os.path.basename(argv[0])
            or os.path.basename(argv[0]).startswith("python")
        ):
            argv = argv[1:]
        positional = [arg for arg in argv if not arg.startswith("-")]
        if positional:
            self._prefill = " ".join(positional)
        if self._window is not None:
            self._window._entry.set_text(self._prefill)
        self.activate()
        return 0

    def do_activate(self):
        if self._window is None:
            self._window = RunDialogWindow(
                application=self,
                prefill=self._prefill,
            )
            self._window.connect("destroy", self._on_window_destroy)

        self._window.present()

    def _on_window_destroy(self, _window):
        self._window = None


def build_parser():
    parser = argparse.ArgumentParser(
        prog="bakeryos-run-dialog",
        description=_("Show a Run dialog to launch an app or command."),
    )
    parser.add_argument(
        "command",
        nargs="*",
        help=_("command or app name to prefill in the dialog"),
    )
    parser.add_argument(
        "--dry-run",
        "--print-action",
        action="store_true",
        dest="dry_run",
        help=_("print how the command would be launched and exit"),
    )
    parser.add_argument(
        "--version", action="store_true", help=_("print the version and exit")
    )
    return parser


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    parser = build_parser()
    args, _unknown = parser.parse_known_args(argv[1:])

    if args.version:
        print(f"bakeryos-run-dialog {__version__}")
        return 0

    command = " ".join(args.command)

    if args.dry_run:
        manual = list(argv[1:])
        for flag in ("--dry-run", "--print-action", "--"):
            if flag in manual:
                manual.remove(flag)
        command = " ".join(manual) or command

        if not command:
            print(_("No command given."), file=sys.stderr)
            return 2
        try:
            plan = resolve(command, collect_apps())
        except RunError as error:
            print(str(error), file=sys.stderr)
            return 1
        if plan is None:
            print(_('Could not find "%s"') % command.split()[0], file=sys.stderr)
            return 1
        print(describe(plan))
        return 0

    app = RunDialogApplication(prefill=command)
    return app.run(argv)
