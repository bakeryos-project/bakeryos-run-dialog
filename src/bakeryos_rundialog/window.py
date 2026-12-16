import gettext
import os
import shlex

import gi

gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gdk, GLib, Gtk

from . import APP_ID
from .history import add_entry, load_history, save_history
from .runner import (
    RunError,
    collect_apps,
    collect_path_executables,
    execute_plan,
    resolve,
)

_ = gettext.gettext


class RunDialogWindow(Gtk.Window):
    def __init__(self, application, prefill=""):
        super().__init__(application=application)
        self._apps = collect_apps()
        self._history = load_history()

        self.set_title(_("Run"))
        self.set_modal(True)
        self.set_resizable(False)
        self.set_default_size(480, -1)
        self.set_icon_name(APP_ID)
        self.set_titlebar(Adw.HeaderBar())

        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=16,
            margin_top=24,
            margin_bottom=24,
            margin_start=24,
            margin_end=24,
        )
        self.set_child(content)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        content.append(top)

        theme = Gtk.IconTheme.get_for_display(self.get_display())
        icon_name = APP_ID if theme.has_icon(APP_ID) else "system-run-symbolic"
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_pixel_size(32)
        icon.set_valign(Gtk.Align.START)
        top.append(icon)

        label = Gtk.Label(
            label=_(
                "Type the name of a program, folder or document, "
                "and GNOME will open it for you."
            )
        )
        label.set_wrap(True)
        label.set_hexpand(True)
        label.set_xalign(0)
        top.append(label)

        self._entry = Gtk.Entry(
            placeholder_text=_("Type a command or app name")
        )
        self._entry.set_icon_from_icon_name(
            Gtk.EntryIconPosition.SECONDARY, "system-search-symbolic"
        )
        self._entry.set_text(prefill)
        self._entry.connect("activate", lambda _entry: self._confirm())
        content.append(self._entry)
        self._setup_completion()

        self._history_box = Gtk.ListBox()
        self._history_box.set_selection_mode(Gtk.SelectionMode.NONE)
        self._history_box.set_activate_on_single_click(False)
        self._history_box.connect("row-activated", self._on_history_row)

        self._history_scroll = Gtk.ScrolledWindow(
            vadjustment=Gtk.Adjustment(lower=0, upper=0, page_size=0, step_increment=20, page_increment=80),
            propagate_natural_height=True,
            min_content_height=96,
            max_content_height=160,
        )
        self._history_scroll.set_child(self._history_box)
        self._rebuild_history_rows()
        content.append(self._history_scroll)

        self._status = Gtk.Label(label="")
        self._status.set_wrap(True)
        self._status.set_xalign(0)
        content.append(self._status)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        self._browse_button = Gtk.Button(label=_("Browse..."))
        self._browse_button.connect("clicked", lambda _b: self._browse())
        buttons.append(self._browse_button)

        spacer = Gtk.Box(hexpand=True)
        buttons.append(spacer)

        cancel = Gtk.Button(label=_("Cancel"))
        cancel.connect("clicked", lambda _b: self.close())
        buttons.append(cancel)

        self._ok_button = Gtk.Button(label=_("OK"))
        self._ok_button.add_css_class("suggested-action")
        self._ok_button.connect("clicked", lambda _b: self._confirm())
        buttons.append(self._ok_button)
        self.set_default_widget(self._ok_button)
        content.append(buttons)

        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self._on_key_pressed)
        self.add_controller(keys)

    def present(self):
        super().present()
        self._entry.grab_focus()
        self._entry.set_position(-1)

    def _setup_completion(self):
        model = Gtk.ListStore.new([str])
        seen = set()

        def add(text):
            if text and text not in seen:
                seen.add(text)
                model.append([text])

        for entry_text in self._history:
            add(entry_text)
        for app in self._apps:
            add(app.name)
            add(app.app_id.removesuffix(".desktop"))
        for name in collect_path_executables():
            add(name)

        completion = Gtk.EntryCompletion.new()
        completion.set_model(model)
        completion.set_text_column(0)
        completion.set_inline_completion(False)
        completion.set_popup_completion(True)
        completion.set_popup_single_match(False)
        self._entry.set_completion(completion)

    def _rebuild_history_rows(self):
        while True:
            row = self._history_box.get_first_child()
            if row is None:
                break
            self._history_box.remove(row)

        for entry_text in self._history:
            label = Gtk.Label(label=entry_text)
            label.set_xalign(0)
            label.set_ellipsize(3)
            row = Gtk.ListBoxRow()
            row.set_child(label)
            self._history_box.append(row)

        self._history_scroll.set_visible(bool(self._history))

    def _on_history_row(self, _box, row):
        command = row.get_child().get_text()
        if command:
            self._entry.set_text(command)
            self._entry.grab_focus()
            self._entry.set_position(-1)
            self._confirm()

    def _browse(self):
        dialog = Gtk.FileDialog.new()
        dialog.set_title(_("Choose a program"))
        dialog.set_modal(True)

        def on_open(_dialog, result):
            try:
                path = dialog.open_finish(result).get_path()
            except GLib.Error:
                return
            if path:
                self._entry.set_text(shlex.quote(path) if " " in path else path)
                self._entry.grab_focus()
                self._entry.set_position(-1)

        dialog.open(self, None, on_open)

    def _on_key_pressed(self, _controller, keyval, _keycode, _state):
        if keyval == Gdk.KEY_Escape:
            self.close()
            return True
        return False

    def _set_status_error(self, text):
        self._status.set_text(text)
        self._status.add_css_class("error")

    def _confirm(self):
        command = self._entry.get_text().strip()
        if not command:
            return

        self._status.set_text("")
        self._status.remove_css_class("error")

        try:
            plan = resolve(command, self._apps)
        except RunError as error:
            self._set_status_error(str(error))
            return

        if plan is None:
            first = command.split()[0] if command.split() else command
            self._set_status_error(_('Could not find "%s"') % first)
            return

        try:
            execute_plan(plan, self._apps)
        except (GLib.Error, RunError) as error:
            message = getattr(error, "message", str(error))
            self._set_status_error(message)
            return

        self._history = add_entry(self._history, command)
        try:
            save_history(self._history)
        except OSError:
            pass
        self.close()
