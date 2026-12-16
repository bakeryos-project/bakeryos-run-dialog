# BakeryOS Run Dialog

A small GTK4/libadwaita Run dialog for BakeryOS, written in Python, in
the style of the Windows Win+R window: type the name of a program or a
command with arguments, press OK or Enter, and it launches. Esc cancels.

## What it accepts

Resolution happens in this order:

1. A path containing `/` that is an executable file (for example
   `/usr/bin/firefox` or `~/bin/tool`).
2. A desktop file id such as `org.gnome.Calculator.desktop`.
3. With no arguments: an installed app matched by id, exact name,
   name prefix, or keyword.
4. A command found in `PATH`, with whatever arguments follow it.
5. A full app name containing spaces, such as `Text Editor`.

So `calculator`, `Text Editor`, `firefox --private-window` and
`/usr/local/bin/my-tool --flag` all work. Successful commands are kept
in `~/.local/share/bakeryos-run-dialog/history.txt` (newest first, up
to 20), offered in the entry completion, and listed under the entry —
click a history row to run it again. The Browse button opens a file
chooser and fills in the chosen program path.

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

## Requirements

- Python 3 with PyGObject (`python-gobject`)
- GTK 4 and libadwaita
- Meson and Ninja to build

Example for Arch Linux:

```bash
sudo pacman -S --needed python python-gobject gtk4 libadwaita meson ninja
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

## Packaging

The project includes a `PKGBUILD` in the BakeryOS `PKGBUILDS`
repository (`bakeryos-run-dialog`). Build and install with:

```bash
makepkg -si
```

`bakeryos-gnome-extension` is an optdepend: it provides the Super+R
shortcut. Without the extension the dialog can still be launched from a
terminal or a menu.

## License

This project is released under the GNU GPL v3.0 or later.
