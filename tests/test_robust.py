import importlib.util
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "robust_launch", os.path.join(os.path.dirname(__file__), "..", "scripts", "launch.py"))
launch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(launch)


class LaunchRobustnessTests(unittest.TestCase):
    def test_proxy_parsing_stays_compatible(self):
        self.assertEqual(launch.parse_proxy("127.0.0.1")["server"], "http://127.0.0.1:8080")
        self.assertEqual(launch.parse_proxy("socks5h://[::1]:1080")["server"], "socks5://[::1]:1080")
        with self.assertRaisesRegex(ValueError, "SOCKS5"):
            launch.parse_proxy("socks5://user:pass@127.0.0.1:1080")

    def test_profile_lock_rejects_concurrent_owner_and_releases(self):
        with tempfile.TemporaryDirectory() as profile:
            with launch.profile_lock(profile):
                with self.assertRaisesRegex(RuntimeError, "正在被本启动器使用"):
                    with launch.profile_lock(profile):
                        pass
            with launch.profile_lock(profile):
                pass

    def test_open_context_sets_timeout_and_restricts_profile(self):
        class Chromium:
            def launch_persistent_context(self, profile, **kwargs):
                self.profile, self.kwargs = profile, kwargs
                return "context"

        class Playwright:
            chromium = Chromium()

        with tempfile.TemporaryDirectory() as root:
            profile = os.path.join(root, "profile")
            result = launch.open_headed_context(Playwright(), profile, launch_timeout=1234)
            self.assertEqual(result, "context")
            self.assertEqual(Playwright.chromium.kwargs["timeout"], 1234)
            self.assertEqual(os.stat(profile).st_mode & 0o777, 0o700)

    def test_actionable_launch_error_classification(self):
        message = launch._launch_error(RuntimeError("SingletonLock exists"), "/tmp/p")
        self.assertIn("不要在进程运行时删锁", message)
        message = launch._launch_error(RuntimeError("Timed out"), "/tmp/p")
        self.assertIn("--launch-timeout", message)

    def test_context_is_closed_after_navigation_exception(self):
        class Page:
            url = "about:blank"

            def goto(self, *args, **kwargs):
                raise RuntimeError("navigation failed")

        class Context:
            pages = [Page()]
            closed = False

            def close(self):
                self.closed = True

        context = Context()

        class Chromium:
            def launch_persistent_context(self, *args, **kwargs):
                return context

        class Pw:
            chromium = Chromium()

        class Manager:
            def __enter__(self):
                return Pw()

            def __exit__(self, *args):
                return False

        fake_sync = type("Sync", (), {"sync_playwright": staticmethod(lambda: Manager())})
        fake_playwright = type("PlaywrightModule", (), {"sync_api": fake_sync})
        with tempfile.TemporaryDirectory() as root, patch.dict("sys.modules", {"playwright": fake_playwright, "playwright.sync_api": fake_sync}), patch("sys.argv", ["launch.py", "--headless", "--profile", root]):
            with redirect_stderr(StringIO()):
                self.assertEqual(launch.main(), 1)
            self.assertTrue(context.closed)
            with launch.profile_lock(root):
                pass


if __name__ == "__main__":
    unittest.main()
