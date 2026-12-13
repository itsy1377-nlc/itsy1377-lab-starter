"""The .env loader: reads settings, and never shows a secret."""
import io
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from ckagent.env import MissingSettingError, describe_settings, load_env, mask, require_env
from tests.fake_api import PRACTICE_KEY
from tests.helpers import FIXTURES, AgentTestCase

SECRET = "fake-secret-value-for-tests-4321"
ROOT = FIXTURES.parent.parent


class EnvTest(AgentTestCase):
    def write_env(self, text):
        path = self.temp / ".env"
        path.write_text(text, encoding="utf-8")
        return path

    def test_load_env_reads_settings(self):
        path = self.write_env(
            "# a comment\n\nLLM_BASE_URL=https://openrouter.ai/api/v1\n"
            f'LLM_API_KEY="{SECRET}"\nLLM_MODEL = some/model:free\nWEIRD=a=b\nno equals sign here\n'
        )
        names = load_env(path)
        self.assertEqual(names, ["LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL", "WEIRD"])
        self.assertEqual(os.environ["LLM_API_KEY"], SECRET)  # quotes removed
        self.assertEqual(os.environ["LLM_MODEL"], "some/model:free")
        self.assertEqual(os.environ["WEIRD"], "a=b")  # split at the first "=" only

    def test_existing_setting_wins(self):
        # A Codespaces secret is already in the environment; an old .env must not replace it.
        os.environ["LLM_API_KEY"] = "from-codespaces-secret"
        load_env(self.write_env("LLM_API_KEY=old-value-from-file\n"))
        self.assertEqual(os.environ["LLM_API_KEY"], "from-codespaces-secret")

    def test_missing_file_is_fine(self):
        self.assertEqual(load_env(self.temp / "missing.env"), [])

    def test_require_env_message_names_the_setting(self):
        with self.assertRaises(MissingSettingError) as caught:
            require_env("LLM_MODEL")
        self.assertIn("LLM_MODEL", str(caught.exception))
        self.assertIn(".env", str(caught.exception))

    def test_mask(self):
        self.assertEqual(mask(SECRET), "****4321")
        self.assertEqual(mask("short"), "****")
        self.assertEqual(mask(""), "(not set)")

    def test_nothing_prints_the_secret(self):
        # Run everything that touches settings and catch all screen output.
        screen = io.StringIO()
        with redirect_stdout(screen), redirect_stderr(screen):
            load_env(self.write_env(f"LLM_API_KEY={SECRET}\n"))
            print(describe_settings())
            require_env("LLM_API_KEY")
        output = screen.getvalue()
        self.assertNotIn(SECRET, output)
        self.assertIn("LLM_API_KEY = ****4321", output)
        self.assertNotIn(PRACTICE_KEY, output)  # set by the test set-up
        self.assertIn("CK_PRACTICE_KEY = ****1234", output)

    def test_check_command_hides_keys(self):
        # python run_agent.py --check
        sys.path.insert(0, str(ROOT))
        self.addCleanup(sys.path.remove, str(ROOT))
        import run_agent
        os.environ["LLM_API_KEY"] = SECRET
        screen = io.StringIO()
        with mock.patch.object(sys, "argv", ["run_agent.py", "--check"]), redirect_stdout(screen):
            self.assertEqual(run_agent.main(), 0)
        self.assertNotIn(SECRET, screen.getvalue())
        self.assertIn("****4321", screen.getvalue())

    def test_gitignore_keeps_env_out_of_git(self):
        lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(".env", lines)
