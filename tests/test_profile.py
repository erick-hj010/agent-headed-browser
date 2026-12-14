import os
import stat
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import Mock, patch

from support import Sandbox, launch


class Profile(Sandbox):
    def test_create_before_launch(self):
        def inspect(path, **options):
            self.assertTrue(path.is_dir())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
            self.assertEqual(options, launch.build_launch_kwargs(locale='zh-CN'))
            return self.context

        self.start.side_effect = inspect
        result = launch.open_headed_context(self.browser, self.profile, locale='zh-CN')
        self.assertIs(result, self.context)
        self.context.close.assert_not_called()

    def test_existing_directory(self):
        self.profile.mkdir(parents=True)
        self.profile.chmod(0o755)
        marker = self.profile / 'marker'
        marker.touch()
        launch.open_headed_context(self.browser, self.profile)
        self.assertTrue(marker.exists())
        self.assertEqual(stat.S_IMODE(self.profile.stat().st_mode), 0o700)

    def test_regular_file(self):
        self.profile.parent.mkdir()
        self.profile.touch()
        with self.assertRaises(FileExistsError):
            launch.open_headed_context(self.browser, self.profile)
        self.start.assert_not_called()

    def test_bad_configuration(self):
        with self.assertRaises(ValueError):
            launch.open_headed_context(self.browser, self.profile, proxy='file://host')
        self.start.assert_not_called()

    def test_lock_propagates_to_caller(self):
        self.start.side_effect = RuntimeError('SingletonLock')
        with self.assertRaisesRegex(RuntimeError, 'SingletonLock'):
            launch.open_headed_context(self.browser, self.profile)

    def test_simultaneous_directory_creation(self):
        ready = Barrier(2, timeout=5)

        def create(browser):
            ready.wait()
            return launch.open_headed_context(browser, self.profile)

        browsers = [Mock(), Mock()]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(create, browsers))
        self.assertEqual(results, [item.chromium.launch_persistent_context.return_value for item in browsers])
        self.assertEqual(stat.S_IMODE(self.profile.stat().st_mode), 0o700)

    def test_helper_permission_failure_visible(self):
        self.profile.mkdir(parents=True)
        self.profile.chmod(0o755)
        with patch.object(os, 'chmod', side_effect=PermissionError('mock denied')):
            with self.assertRaisesRegex(PermissionError, '权限收紧到 700 失败'):
                launch.open_headed_context(self.browser, self.profile)
        self.start.assert_not_called()

    def test_cli_permission_failure_visible(self):
        self.profile.mkdir(parents=True)
        self.profile.chmod(0o755)
        with patch.object(os, 'chmod', side_effect=PermissionError('mock denied')):
            status = self.invoke('--profile', str(self.profile))
        self.assertEqual(status, 2)
        self.assertIn('档案目录准备失败', self.stderr.getvalue())
        self.assertIn('权限收紧到 700 失败', self.stderr.getvalue())
        self.start.assert_not_called()
