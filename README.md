# BakeryOS Run Dialog

A small GTK4/libadwaita Run dialog for BakeryOS, written in Python, in
the style of the Windows Win+R window: type the name of a program or a
command with arguments, press OK or Enter, and it launches. Esc cancels.

## Super+R shortcut

A normal Wayland application cannot intercept a global key such as
Super+R: the compositor owns it. On BakeryOS the shortcut therefore
lives in the `bakeryos-gnome-extension`, which registers
`run-dialog-keybinding` (default Super+R) with GNOME Shell and launches
this dialog when `bakeryos-run-dialog` is present in PATH. Super+R has
no default GNOME binding, so nothing else is overridden. The key can be
changed with:

```bash
dconf write /org/gnome/shell/extensions/bakeryos/run-dialog-keybinding "['<Super>r']"
```

## Build and run

```bash
meson setup build
meson compile -C build
meson test -C build
./build/src/bakeryos-run-dialog
```

To install it on the system (into `/usr/local`, which GNOME Shell's
PATH includes):

```bash
meson install -C build
```

## Command line

```text
bakeryos-run-dialog [COMMAND...]
bakeryos-run-dialog --dry-run COMMAND...
bakeryos-run-dialog --version
```

The positional command pre-fills the entry. `--dry-run` prints how the
command would be launched (for example
`desktop: org.gnome.Calculator.desktop` or
`exec: /usr/bin/firefox --private-window`) without launching anything.

Keyboard in the dialog: Enter/OK runs the command, Esc cancels, and the
completion popup suggests apps, PATH commands, and history entries
while typing.

## License

This project is released under the GNU GPL v3.0 or later.
