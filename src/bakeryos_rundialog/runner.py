import gettext
import os
from dataclasses import dataclass, field

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib

_ = gettext.gettext


class RunError(Exception):
    pass


@dataclass
class AppCandidate:
    name: str
    app_id: str
    executable: str = ""
    keywords: tuple = ()
    info: object = field(default=None, repr=False, compare=False)


@dataclass
class LaunchPlan:
    kind: str
    argv: list = field(default_factory=list)
    app_id: str | None = None
    args: list = field(default_factory=list)


def split_command(command):
    if not command.strip():
        return []

    try:
        _ok, argv = GLib.shell_parse_argv(command)
    except GLib.Error as error:
        raise RunError(error.message) from None
    return argv


def _app_by_id(apps, token):
    for app in apps:
        if app.app_id == token or app.app_id == token + ".desktop":
            return app
    return None


def _app_by_name(apps, text):
    lowered = text.lower()
    for app in apps:
        if app.name.lower() == lowered:
            return app
    named = [app for app in apps if app.name.lower().startswith(lowered)]
    if named:
        return min(named, key=lambda app: len(app.name))
    for app in apps:
        if any(keyword.lower() == lowered for keyword in app.keywords):
            return app
    return None


def _binary_plan(token, rest, find_program):
    found = find_program(token)
    if found:
        return LaunchPlan(kind="binary", argv=[found, *rest])
    return None


def resolve(command, apps=(), find_program=None):
    if find_program is None:
        find_program = GLib.find_program_in_path

    tokens = split_command(command.strip())
    if not tokens:
        return None

    first, rest = tokens[0], tokens[1:]

    if "/" in first:
        path = os.path.expandvars(os.path.expanduser(first))
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return LaunchPlan(kind="path", argv=[path, *rest])
        return None

    if first.endswith(".desktop"):
        app = _app_by_id(apps, first)
        if app is None:
            return None
        if rest and app.executable:
            plan = _binary_plan(app.executable, rest, find_program)
            if plan:
                return plan
        return LaunchPlan(kind="desktop", app_id=app.app_id, args=rest)

    if not rest:
        by_id = _app_by_id(apps, first)
        if by_id:
            return LaunchPlan(kind="desktop", app_id=by_id.app_id)
        by_name = _app_by_name(apps, first)
        if by_name:
            return LaunchPlan(kind="desktop", app_id=by_name.app_id)

    plan = _binary_plan(first, rest, find_program)
    if plan:
        return plan

    full_name = _app_by_name(apps, command.strip())
    if full_name:
        return LaunchPlan(kind="desktop", app_id=full_name.app_id, args=rest)

    return None


def describe(plan):
    if plan.kind == "desktop":
        text = f"desktop: {plan.app_id}"
        if plan.args:
            text += " " + " ".join(plan.args)
        return text
    return "exec: " + " ".join(plan.argv)


def collect_apps():
    apps = []
    seen = set()
    for info in Gio.AppInfo.get_all():
        if not info.should_show():
            continue
        app_id = info.get_id() or ""
        name = info.get_name() or ""
        if not app_id or not name or app_id in seen:
            continue
        seen.add(app_id)
        apps.append(
            AppCandidate(
                name=name,
                app_id=app_id,
                executable=info.get_executable() or "",
                keywords=tuple(info.get_keywords() or ()),
                info=info,
            )
        )
    return apps


def collect_path_executables():
    names = set()
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if not directory or not os.path.isdir(directory):
            continue
        try:
            entries = os.listdir(directory)
        except OSError:
            continue
        for entry in entries:
            path = os.path.join(directory, entry)
            if os.path.isfile(path) and os.access(path, os.X_OK):
                names.add(entry)
    return sorted(names)


def execute_plan(plan, apps=()):
    if plan.kind == "desktop":
        for app in apps:
            if app.app_id == plan.app_id and app.info is not None:
                app.info.launch([], None)
                return
        raise RunError(_("%s is no longer installed") % plan.app_id)

    launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.NONE)
    launcher.spawnv(plan.argv)
