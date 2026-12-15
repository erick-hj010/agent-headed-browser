import os
import stat
import sys
import unittest
from unittest.mock import Mock, call, patch

from support import Sandbox


class Startup(Sandbox):
    def test_entry_success(self):
        with self.assertRaises(SystemExit) as stopped:
            self.invoke(entry=True)
        self.assertEqual(stopped.exception.code, 0)
        self.page.goto.assert_called_once_with('about:blank', wait_until='domcontentloaded', timeout=60000)
        self.context.new_page.assert_not_called()
        self.context.wait_for_event.assert_not_called()
        self.page.screenshot.assert_not_called()
        self.context.close.assert_called_once_with()
        for token in ('直连', '中文', '标题', self.page.url):
            self.assertIn(token, self.stdout.getvalue())
        self.assertFalse(self.stderr.getvalue())

    def test_entry_dependency_missing(self):
        with patch.dict(sys.modules, {'playwright.sync_api': None}), self.assertRaises(SystemExit) as stopped:
            self.invoke(entry=True)
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn('缺依赖', self.stderr.getvalue())
        self.factory.assert_not_called()

    def test_display_missing(self):
        del os.environ['DISPLAY']
        self.assertEqual(self.invoke(), 2)
        self.assertIn('DISPLAY', self.stderr.getvalue())
        self.factory.assert_not_called()

    def test_display_not_required_on_mac(self):
        del os.environ['DISPLAY']
        with patch.object(sys, 'platform', 'darwin'):
            self.assertEqual(self.invoke(), 0)

    def test_invalid_proxy_precedes_profile_creation(self):
        self.assertEqual(self.invoke('--proxy', 'host:bad', '--profile', str(self.profile)), 2)
        self.assertIn('代理地址不对', self.stderr.getvalue())
        self.assertFalse(self.profile.exists())
        self.factory.assert_not_called()

    def test_full_options(self):
        del os.environ['DISPLAY']
        executable = '/mock folder/browser; literal'
        url = 'https://example.invalid/?a=1&b=2'
        screenshot = str(self.profile / '截图 1.png')
        self.assertEqual(self.invoke('--profile', str(self.profile), '--proxy', 'host:8888',
                                     '--headless', '--locale', 'zh-CN', '--timezone', 'UTC',
                                     '--ignore-https-errors', '--executable', executable,
                                     '--url', url, '--screenshot', screenshot), 0)
        self.assertEqual(self.start.call_args.args, (str(self.profile),))
        self.assertEqual(stat.S_IMODE(self.profile.stat().st_mode), 0o700)
        options = self.start.call_args.kwargs
        self.assertEqual(options['executable_path'], executable)
        self.assertEqual(options['timezone_id'], 'UTC')
        self.assertEqual(options['locale'], 'zh-CN')
        self.assertEqual(options['proxy'], {'server': 'http://host:8888'})
        self.assertIs(options['ignore_https_errors'], True)
        self.assertIs(options['headless'], True)
        self.page.goto.assert_called_once_with(url, wait_until='domcontentloaded', timeout=60000)
        self.page.screenshot.assert_called_once_with(path=screenshot)
        self.assertIn(screenshot, self.stdout.getvalue())

    def test_directory_error_exits_manager(self):
        with patch('os.makedirs', side_effect=PermissionError('mkdir')):
            self.assertEqual(self.invoke(), 2)
        self.manager.__exit__.assert_called_once()
        self.start.assert_not_called()

    def test_manager_enter_failure(self):
        self.manager.__enter__.side_effect = RuntimeError('driver unavailable')
        # v0.2.5 起驱动启动失败受控返回 1（--json 下进报告），不再裸抛
        self.assertEqual(self.invoke(), 1)
        self.assertIn('driver unavailable', self.stderr.getvalue())
        self.start.assert_not_called()

    def test_lock_message(self):
        self.start.side_effect = RuntimeError('SingletonLock')
        self.assertEqual(self.invoke(), 1)
        self.assertIn('档案被占用', self.stderr.getvalue())
        self.manager.__exit__.assert_called_once_with(None, None, None)

    def test_in_use_message(self):
        self.start.side_effect = RuntimeError('already in use')
        self.assertEqual(self.invoke(), 1)
        self.assertIn('档案被占用', self.stderr.getvalue())

    def test_launch_error_truncated(self):
        self.start.side_effect = RuntimeError('文' * 501)
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(self.stderr.getvalue(), '启动失败：' + '文' * 500 + '\n')
        self.context.close.assert_not_called()

    def test_proxy_output_redacted(self):
        self.invoke('--proxy', 'http://tag:MOCK_ONLY@host:8080')
        self.assertNotIn('MOCK_ONLY', self.stdout.getvalue() + self.stderr.getvalue())


class Lifecycle(Sandbox):
    def test_no_existing_page(self):
        self.context.pages = []
        self.context.new_page.side_effect = [self.page, self.ip]
        self.check_ip(0)
        self.assertEqual(self.context.new_page.call_count, 2)
        self.page.evaluate.assert_called_once()

    def test_first_page_only(self):
        other = Mock()
        self.context.pages.append(other)
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(other.mock_calls, [])
        self.page.goto.assert_called_once()

    def test_navigation_failure_stops_pipeline(self):
        self.page.goto.side_effect = TimeoutError('x' * 301)
        self.assertEqual(self.invoke('--check-ip', '--hold', '1', '--screenshot', 'mock.png'), 1)
        self.assertEqual(self.stderr.getvalue().splitlines()[0], '打开页面失败：' + 'x' * 300)
        self.context.close.assert_called_once_with()
        self.page.evaluate.assert_not_called()
        self.context.new_page.assert_not_called()
        self.page.screenshot.assert_not_called()
        self.context.wait_for_event.assert_not_called()

    def test_evaluation_error_cleanup(self):
        self.page.evaluate.side_effect = RuntimeError('evaluate')
        # v0.2.5 起页面信息读取失败受控返回 1，不再裸抛 traceback
        self.assertEqual(self.invoke(), 1)
        self.assertIn('evaluate', self.stderr.getvalue())
        self.context.close.assert_called_once_with()
        self.manager.__exit__.assert_called_once()

    def test_title_error_cleanup(self):
        self.page.title.side_effect = RuntimeError('title')
        self.assertEqual(self.invoke(), 1)
        self.assertIn('title', self.stderr.getvalue())
        self.context.close.assert_called_once_with()

    def test_negative_hold(self):
        with self.assertRaises(SystemExit) as stopped:
            self.invoke('--hold=-1')
        self.assertEqual(stopped.exception.code, 2)
        self.context.wait_for_event.assert_not_called()

    def test_timeout_then_screenshot_then_close(self):
        order = Mock()
        order.attach_mock(self.context.wait_for_event, 'wait')
        order.attach_mock(self.page.screenshot, 'capture')
        order.attach_mock(self.context.close, 'close')
        self.context.wait_for_event.side_effect = TimeoutError()
        self.assertEqual(self.invoke('--hold', '2', '--screenshot', 'mock.png'), 0)
        self.assertEqual(order.mock_calls, [call.wait('close', timeout=2000),
                                            call.capture(path='mock.png'), call.close()])

    def test_manual_close_before_capture(self):
        self.context.wait_for_event.return_value = None
        self.page.screenshot.side_effect = RuntimeError('x' * 201)
        self.context.close.side_effect = RuntimeError('already closed')
        self.assertEqual(self.invoke('--hold', '1', '--screenshot', 'mock.png'), 1)
        self.assertEqual(self.stderr.getvalue(), '截图失败（窗口可能已关）：' + 'x' * 200 + '\n')
        self.manager.__exit__.assert_called_once_with(None, None, None)

    def test_interrupt_not_swallowed(self):
        self.context.wait_for_event.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.invoke('--hold', '1')
        self.context.close.assert_called_once_with()
