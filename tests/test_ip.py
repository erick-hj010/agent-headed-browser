import json
import unittest
from unittest.mock import Mock, call

from support import Sandbox


class CheckIP(Sandbox):
    def test_success(self):
        self.body.return_value = json.dumps({'status': 'success', 'country': '示例',
                                             'hosting': False, 'proxy': False})
        self.check_ip(0)
        self.ip.goto.assert_called_once_with(
            'http://ip-api.com/json/?fields=status,country,regionName,city,isp,proxy,hosting,timezone,query',
            wait_until='domcontentloaded', timeout=30000)
        self.body.assert_called_once_with()
        self.assertIn('示例', self.stdout.getvalue())
        self.assertNotIn('警告', self.stdout.getvalue())
        self.assertFalse(self.stderr.getvalue())

    def test_proxy_advisory(self):
        self.body.return_value = '{"status":"success","proxy":true,"hosting":false}'
        self.check_ip(0)
        self.assertIn('proxy=true', self.stdout.getvalue())

    def test_hosting_and_proxy(self):
        self.body.return_value = '{"status":"success","proxy":true,"hosting":true}'
        self.check_ip(1)
        self.assertIn('hosting=true', self.stdout.getvalue())
        self.assertIn('proxy=true', self.stdout.getvalue())

    def test_failure_status_precedence(self):
        self.body.return_value = '{"status":"fail","hosting":true}'
        self.check_ip(1)
        self.assertIn('没成功', self.stderr.getvalue())
        self.assertNotIn('hosting=true', self.stdout.getvalue())

    def test_missing_hosting(self):
        self.body.return_value = '{"status":"success","proxy":false}'
        self.check_ip(1)
        self.assertIn('未返回有效 hosting 字段', self.stderr.getvalue())

    def test_non_bool_hosting(self):
        self.body.return_value = '{"status":"success","hosting":0,"proxy":false}'
        self.check_ip(1)
        self.assertIn('未返回有效 hosting 字段', self.stderr.getvalue())

    def test_string_hosting(self):
        self.body.return_value = '{"status":"success","hosting":"false","proxy":false}'
        self.check_ip(1)
        self.assertIn('未返回有效 hosting 字段', self.stderr.getvalue())
        self.assertNotIn('hosting=true', self.stdout.getvalue())

    def test_missing_status(self):
        self.body.return_value = '{}'
        self.check_ip(1)
        self.assertIn('没成功', self.stderr.getvalue())

    def test_non_object(self):
        self.body.return_value = '[]'
        self.check_ip(1)
        self.assertIn('查询失败', self.stderr.getvalue())

    def test_invalid_json(self):
        self.body.return_value = '<html>'
        self.check_ip(1)
        self.assertIn('查询失败', self.stderr.getvalue())

    def test_no_response(self):
        self.ip.goto.return_value = None
        self.check_ip(1)
        self.assertIn('查询失败', self.stderr.getvalue())

    def test_response_read_failure(self):
        self.body.side_effect = OSError('mock read')
        self.check_ip(1)
        self.assertIn('mock read', self.stderr.getvalue())

    def test_timeout(self):
        self.ip.goto.side_effect = TimeoutError('mock timeout')
        self.check_ip(1)
        self.assertIn('mock timeout', self.stderr.getvalue())
        self.body.assert_not_called()

    def test_error_preserved_through_hold_and_screenshot(self):
        order = Mock()
        order.attach_mock(self.ip.close, 'close_ip')
        order.attach_mock(self.context.wait_for_event, 'wait')
        order.attach_mock(self.page.screenshot, 'capture')
        order.attach_mock(self.context.close, 'close_context')
        self.body.return_value = '{"status":"fail"}'
        self.page.screenshot.side_effect = RuntimeError('closed')
        self.assertEqual(self.invoke('--check-ip', '--hold', '3', '--screenshot', 'mock.png'), 1)
        self.assertEqual(order.mock_calls, [call.close_ip(), call.wait('close', timeout=3000),
                                            call.capture(path='mock.png'), call.close_context()])

    def test_query_page_creation_failure_returns_one(self):
        self.context.new_page.side_effect = RuntimeError('mock new page')
        self.assertEqual(self.invoke('--check-ip'), 1)

    def test_close_does_not_mask_failed_check(self):
        self.body.return_value = '{"status":"fail"}'
        self.ip.close.side_effect = RuntimeError('mock close')
        self.assertEqual(self.invoke('--check-ip'), 1)

    def test_context_cleanup_when_ip_page_disappears(self):
        self.ip.close.side_effect = RuntimeError('mock close')
        try:
            self.invoke('--check-ip')
        except RuntimeError as error:
            self.assertEqual(str(error), 'mock close')
        self.context.close.assert_called_once_with()
        self.manager.__exit__.assert_called_once()
