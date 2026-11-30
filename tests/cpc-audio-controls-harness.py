"""Check multi-browser result handling without requiring browser runtimes."""
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from playwright.sync_api import Error as PlaywrightError

spec = importlib.util.spec_from_file_location(
    "cpc_audio_controls", Path(__file__).with_name("cpc-audio-controls.py"))
controls = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controls)


class BrowserResultsTests(unittest.TestCase):
    def run_matrix(self, unavailable=(), failed=(), require_all=False):
        names = ["chromium", "firefox", "webkit"]
        browsers = {name: Mock(name=name) for name in names}
        engines = {}
        for name in names:
            launch = Mock(return_value=browsers[name])
            if name in unavailable:
                launch.side_effect = PlaywrightError(f"{name} runtime missing")
            engines[name] = SimpleNamespace(launch=launch)
        attempted = []

        def scenarios(browser, base, port):
            name = next(name for name in names if browsers[name] is browser)
            attempted.append(name)
            self.assertEqual((base, port), ("http://test/editor/", 1234))
            if name in failed:
                raise AssertionError(f"{name} sound control failed")

        output = io.StringIO()
        with patch.object(controls, "run_scenarios", side_effect=scenarios), \
                patch.object(controls.shutil, "which", return_value=None), \
                redirect_stdout(output), redirect_stderr(output):
            code = controls.run_browsers(
                SimpleNamespace(**engines), names, "http://test/editor/", 1234,
                require_all=require_all)
        for name in names:
            self.assertEqual(browsers[name].close.call_count, int(name not in unavailable))
        # Never apply Chromium-specific launch flags to other engines.
        engines["firefox"].launch.assert_called_once_with()
        engines["webkit"].launch.assert_called_once_with()
        return code, output.getvalue(), attempted

    def test_all_engines_run_the_same_suite(self):
        code, output, attempted = self.run_matrix()
        self.assertEqual(code, 0)
        self.assertEqual(attempted, ["chromium", "firefox", "webkit"])
        self.assertIn("chromium=PASS, firefox=PASS, webkit=PASS", output)
        self.assertNotIn("Coverage incomplete", output)

    def test_missing_engines_are_explicit_not_passed(self):
        code, output, attempted = self.run_matrix(unavailable=("firefox", "webkit"))
        self.assertEqual(code, 0)
        self.assertEqual(attempted, ["chromium"])
        for name in ("firefox", "webkit"):
            self.assertIn(f"UNAVAILABLE {name}:", output)
            self.assertIn(f"{name}=UNAVAILABLE", output)
            self.assertNotIn(f"PASS {name}:", output)
        self.assertIn("Coverage incomplete", output)

    def test_strict_mode_rejects_partial_coverage(self):
        code, _, _ = self.run_matrix(unavailable=("webkit",), require_all=True)
        self.assertEqual(code, 1)

    def test_no_available_browser_never_succeeds(self):
        code, _, attempted = self.run_matrix(
            unavailable=("chromium", "firefox", "webkit"))
        self.assertEqual(code, 1)
        self.assertEqual(attempted, [])

    def test_scenario_failure_is_not_an_unavailable_runtime(self):
        code, output, attempted = self.run_matrix(failed=("firefox",))
        self.assertEqual(code, 1)
        self.assertEqual(attempted, ["chromium", "firefox", "webkit"])
        self.assertIn("firefox=FAIL", output)
        self.assertIn("firefox sound control failed", output)
        self.assertNotIn("UNAVAILABLE", output)

    def test_playwright_error_during_suite_is_a_failure(self):
        with patch.object(controls, "run_scenarios", side_effect=PlaywrightError("Page crashed")), \
                patch.object(controls.shutil, "which", return_value=None), \
                redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()):
            browser = Mock()
            engine = SimpleNamespace(launch=Mock(return_value=browser))
            code = controls.run_browsers(
                SimpleNamespace(firefox=engine), ["firefox"], "http://test/", 1234)
        self.assertEqual(code, 1)
        self.assertIn("firefox=FAIL", output.getvalue())
        self.assertNotIn("UNAVAILABLE", output.getvalue())
        browser.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
