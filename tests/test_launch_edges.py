import os, sys
from pathlib import Path
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import launch


class LaunchEdgeTests(unittest.TestCase):
 def test_launch_flags_and_optional_settings(self):
    kwargs = launch.build_launch_kwargs(proxy="http://u:p@localhost:7890", locale="ja-JP", timezone="Asia/Tokyo", headless=True, ignore_https_errors=True)
    self.assertEqual(kwargs["proxy"]["username"], "u")
    self.assertEqual(kwargs["proxy"]["password"], "p")
    self.assertEqual(kwargs["locale"], "ja-JP")
    self.assertEqual(kwargs["timezone_id"], "Asia/Tokyo")
    self.assertTrue(kwargs["headless"] and kwargs["ignore_https_errors"])
    self.assertIn("--force-webrtc-ip-handling-policy=disable_non_proxied_udp", kwargs["args"])
    self.assertEqual(kwargs["ignore_default_args"], ["--enable-automation"])
    self.assertIn("--disable-blink-features=AutomationControlled", kwargs["args"])


 def test_profile_creation_failure_propagates(self):
  with tempfile.TemporaryDirectory() as tmp:
    profile = Path(tmp) / "file" / "profile"
    profile.parent.write_text("not a directory")
    class Chromium:
        def launch_persistent_context(self, *args, **kwargs): raise AssertionError("must not launch")
    class Playwright: chromium = Chromium()
    with self.assertRaises(OSError):
        launch.open_headed_context(Playwright(), str(profile))
