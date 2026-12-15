import json

from support import Sandbox, launch


class JsonReportTests(Sandbox):
    def report(self):
        return json.loads(self.stdout.getvalue())

    def test_json_success(self):
        self.assertEqual(self.invoke('--json', '--url', 'https://example.invalid'), 0)
        report = self.report()
        self.assertTrue(report['ok'])
        self.assertEqual(report['exit_code'], 0)
        self.assertEqual(report['browser'], {'language': '中文', 'outer': [800, 600]})
        self.assertEqual(report['url'], 'https://example.invalid/final')
        self.assertEqual(report['title'], '标题')

    def test_json_hosting_exit(self):
        self.body.return_value = json.dumps(
            {'status': 'success', 'hosting': True, 'proxy': False})
        self.assertEqual(self.invoke('--json', '--check-ip'), 1)
        report = self.report()
        self.assertFalse(report['ok'])
        self.assertEqual(report['exit_code'], 1)
        self.assertTrue(report['ip'])
        self.assertFalse(report['ip_ok'])

    def test_json_redacts_proxy_password(self):
        self.assertEqual(self.invoke(
            '--json', '--proxy', 'http://user:secret@127.0.0.1:7890'), 0)
        output = self.stdout.getvalue()
        self.assertNotIn('secret', output)
        self.assertIn('账密已隐藏', self.report()['proxy'])

    def test_json_invalid_proxy(self):
        self.assertEqual(self.invoke('--json', '--proxy', 'bad://proxy'), 2)
        report = self.report()
        self.assertFalse(report['ok'])
        self.assertEqual(report['exit_code'], 2)

    def test_invalid_timezone_and_locale(self):
        for args in (('--timezone', 'Mars/Olympus'), ('--locale', 'zh_CN')):
            with self.subTest(args=args), self.assertRaises(SystemExit) as raised:
                self.invoke(*args)
            self.assertEqual(raised.exception.code, 2)

    def test_evaluate_exception_json_and_human(self):
        self.page.evaluate.side_effect = RuntimeError('evaluate failed')
        self.assertEqual(self.invoke('--json'), 1)
        report = self.report()
        self.assertFalse(report['ok'])
        self.assertTrue(any('evaluate failed' in error for error in report['errors']))

    def test_evaluate_exception_human(self):
        self.page.evaluate.side_effect = RuntimeError('evaluate failed')
        self.assertEqual(self.invoke(), 1)
        self.assertIn('evaluate failed', self.stderr.getvalue())


if __name__ == '__main__':
    import unittest
    unittest.main()
