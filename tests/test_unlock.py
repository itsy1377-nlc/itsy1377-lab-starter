"""Tests for unlock.py, which opens the locked Lab 3 answer (Decision 85)."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import unlock

SALT = bytes(range(16))
TEXT = b"print('hello')\n" * 20


class LockTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(unlock.unlock(unlock.lock(TEXT, "maple-river-owl-fern-42", SALT), "maple-river-owl-fern-42"), TEXT)

    def test_same_input_gives_same_text(self):
        self.assertEqual(unlock.lock(TEXT, "a-b-1", SALT), unlock.lock(TEXT, "a-b-1", SALT))

    def test_text_does_not_show_the_file(self):
        self.assertNotIn("hello", unlock.lock(TEXT, "a-b-1", SALT))

    def test_wrong_password_is_refused(self):
        with self.assertRaisesRegex(unlock.UnlockError, "wrong password"):
            unlock.unlock(unlock.lock(TEXT, "a-b-1", SALT), "a-b-2")

    def test_spaces_dashes_and_capitals_do_not_matter(self):
        locked = unlock.lock(TEXT, "maple-river-42", SALT)
        for typed in ("Maple River 42", "  maple-river-42\n", "MAPLE - RIVER - 42"):
            self.assertEqual(unlock.unlock(locked, typed), TEXT)

    def test_a_changed_file_is_refused(self):
        lines = unlock.lock(TEXT, "a-b-1", SALT).splitlines()
        body = lines[1]
        lines[1] = ("A" if body[10] != "A" else "B").join([body[:10], body[11:]])
        with self.assertRaises(unlock.UnlockError):
            unlock.unlock("\n".join(lines), "a-b-1")

    def test_not_a_locked_file(self):
        with self.assertRaisesRegex(unlock.UnlockError, "isn't a locked course file"):
            unlock.unlock("hello\nworld\n", "a-b-1")

    def test_bad_salt_is_refused(self):
        with self.assertRaises(unlock.UnlockError):
            unlock.lock(TEXT, "a-b-1", b"short")


class MainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        locked = self.tmp / "locked" / "lab3-analyzer.locked"
        locked.parent.mkdir()
        locked.write_text(unlock.lock(TEXT, "a-b-1", SALT), encoding="ascii")
        self.target = self.tmp / "weeks" / "week4" / "analyzer.py"
        self.fallback = self.tmp / "weeks" / "week4" / "analyzer_from_lab3.py"
        self.patches = [mock.patch.object(unlock, "HERE", self.tmp), mock.patch.object(unlock, "LOCKED", locked),
                        mock.patch.object(unlock, "TARGET", self.target),
                        mock.patch.object(unlock, "FALLBACK", self.fallback)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def run_main(self, typed):
        out = io.StringIO()
        with mock.patch("builtins.input", return_value=typed), redirect_stdout(out):
            rc = unlock.main([])
        return rc, out.getvalue()

    def test_saves_analyzer(self):
        rc, out = self.run_main("a-b-1")
        self.assertEqual(rc, 0)
        self.assertEqual(self.target.read_bytes(), TEXT)
        self.assertIn("weeks/week4/analyzer.py", out)

    def test_never_replaces_the_students_own_file(self):
        self.target.parent.mkdir(parents=True)
        self.target.write_text("mine\n")
        rc, out = self.run_main("a-b-1")
        self.assertEqual(rc, 0)
        self.assertEqual(self.target.read_text(), "mine\n")
        self.assertEqual(self.fallback.read_bytes(), TEXT)
        self.assertIn("wasn't touched", out)

    def test_stops_when_both_files_are_there(self):
        self.target.parent.mkdir(parents=True)
        self.target.write_text("mine\n")
        self.fallback.write_text("older\n")
        rc, _ = self.run_main("a-b-1")
        self.assertEqual(rc, 1)
        self.assertEqual((self.target.read_text(), self.fallback.read_text()), ("mine\n", "older\n"))

    def test_wrong_password_saves_nothing(self):
        rc, out = self.run_main("a-b-2")
        self.assertEqual(rc, 1)
        self.assertFalse(self.target.exists())
        self.assertIn("Nothing was saved", out)


if __name__ == "__main__":
    unittest.main()
