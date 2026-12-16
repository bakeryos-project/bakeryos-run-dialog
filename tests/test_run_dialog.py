import os
import tempfile
import unittest

from bakeryos_rundialog.history import add_entry, load_history, save_history
from bakeryos_rundialog.runner import (
    AppCandidate,
    RunError,
    describe,
    resolve,
    split_command,
)


def fake_find_program(name):
    table = {
        "firefox": "/usr/bin/firefox",
        "code": "/usr/bin/code",
    }
    return table.get(name)


APPS = [
    AppCandidate(
        name="Calculator",
        app_id="org.gnome.Calculator.desktop",
        executable="gnome-calculator",
        keywords=("calc", "math"),
    ),
    AppCandidate(
        name="Firefox",
        app_id="org.mozilla.firefox.desktop",
        executable="firefox",
    ),
    AppCandidate(
        name="Text Editor",
        app_id="org.gnome.TextEditor.desktop",
        executable="gnome-text-editor",
    ),
]


class SplitCommandTest(unittest.TestCase):
    def test_splits_and_unquotes(self):
        self.assertEqual(
            split_command('firefox --private "a b"'),
            ["firefox", "--private", "a b"],
        )

    def test_unbalanced_quote_is_an_error(self):
        with self.assertRaises(RunError):
            split_command('firefox "open')

    def test_empty_command(self):
        self.assertEqual(split_command(""), [])


class ResolveTest(unittest.TestCase):
    def resolve(self, command):
        return resolve(command, APPS, find_program=fake_find_program)

    def test_matches_by_app_id(self):
        plan = self.resolve("org.gnome.Calculator")
        self.assertEqual(plan.kind, "desktop")
        self.assertEqual(plan.app_id, "org.gnome.Calculator.desktop")

    def test_matches_by_exact_name(self):
        plan = self.resolve("calculator")
        self.assertEqual(plan.kind, "desktop")
        self.assertEqual(plan.app_id, "org.gnome.Calculator.desktop")

    def test_matches_by_name_prefix(self):
        plan = self.resolve("text")
        self.assertEqual(plan.app_id, "org.gnome.TextEditor.desktop")

    def test_matches_by_keyword(self):
        plan = self.resolve("math")
        self.assertEqual(plan.app_id, "org.gnome.Calculator.desktop")

    def test_binary_with_arguments_wins_over_app_name(self):
        plan = self.resolve("firefox --private-window")
        self.assertEqual(plan.kind, "binary")
        self.assertEqual(plan.argv, ["/usr/bin/firefox", "--private-window"])

    def test_binary_without_app_match(self):
        plan = self.resolve("code --reuse-window")
        self.assertEqual(plan.argv, ["/usr/bin/code", "--reuse-window"])

    def test_desktop_file_token(self):
        plan = self.resolve("org.gnome.Calculator.desktop")
        self.assertEqual(plan.kind, "desktop")

    def test_full_app_name_with_spaces(self):
        plan = self.resolve("Text Editor")
        self.assertEqual(plan.kind, "desktop")
        self.assertEqual(plan.app_id, "org.gnome.TextEditor.desktop")

    def test_unknown_command(self):
        self.assertIsNone(self.resolve("definitely-not-a-program-xyz"))

    def test_empty_command_resolves_to_none(self):
        self.assertIsNone(self.resolve("   "))

    def test_describe(self):
        self.assertEqual(
            describe(self.resolve("calculator")),
            "desktop: org.gnome.Calculator.desktop",
        )
        self.assertEqual(
            describe(self.resolve("code --reuse-window")),
            "exec: /usr/bin/code --reuse-window",
        )


class HistoryTest(unittest.TestCase):
    def test_add_entry_dedupes_to_front(self):
        entries = add_entry(["firefox", "code"], "code")
        self.assertEqual(entries, ["code", "firefox"])

    def test_add_entry_strips_and_caps(self):
        entries = add_entry([], "  firefox  ", limit=2)
        self.assertEqual(entries, ["firefox"])
        entries = add_entry(entries, "code", limit=2)
        entries = add_entry(entries, "calculator", limit=2)
        self.assertEqual(entries, ["calculator", "code"])

    def test_round_trip_through_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "history.txt")
            save_history(["firefox", "code"], path)
            self.assertEqual(load_history(path), ["firefox", "code"])

    def test_missing_history_is_empty(self):
        self.assertEqual(load_history("/nonexistent/history.txt"), [])


if __name__ == "__main__":
    unittest.main()
