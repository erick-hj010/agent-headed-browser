import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from support import Sandbox, launch


class Proxy(unittest.TestCase):
    def test_defaults(self):
        for raw, expected in [('localhost', 'http://localhost:8080'),
                              ('HTTPS://HOST', 'https://host:8080'),
                              ('Socks5H://Host', 'socks5://host:1080'),
                              ('socks5://[::1]', 'socks5://[::1]:1080')]:
            with self.subTest(raw=raw):
                self.assertEqual(launch.parse_proxy(raw), {'server': expected})

    def test_explicit_port(self):
        for raw in ('http://host:1', 'https://host:65535', 'socks5://[::1]:1081'):
            with self.subTest(raw=raw):
                self.assertEqual(launch.parse_proxy(raw), {'server': raw})

    def test_shorthand(self):
        self.assertEqual(launch.parse_proxy('127.0.0.1:1234'), {'server': 'http://127.0.0.1:1234'})

    def test_http_fields_decoded_once(self):
        self.assertEqual(launch.parse_proxy('https://a%40b:%E4%B8%AD%252F+@host:443/'),
                         {'server': 'https://host:443', 'username': 'a@b', 'password': '中%2F+'})

    def test_user_only(self):
        self.assertEqual(launch.parse_proxy('tag@host'), {'username': 'tag', 'server': 'http://host:8080'})

    def test_unsupported(self):
        for scheme in ('ftp', 'file', 'socks4'):
            with self.subTest(scheme=scheme), self.assertRaisesRegex(ValueError, '不支持'):
                launch.parse_proxy(scheme + '://host')

    def test_no_host(self):
        for raw in ('', 'http://', ':8090', 'https:///path'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, '缺主机名'):
                launch.parse_proxy(raw)

    def test_malformed_authority(self):
        for raw in ('host:-1', 'host:65536', 'host:abc', '[::1', '[bad]', '::1:8080'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                launch.parse_proxy(raw)

    def test_socks_rejection(self):
        for raw in ('socks5://tag@host', 'socks5h://tag:dummy@host'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'SOCKS5.*HTTP'):
                launch.parse_proxy(raw)

    def test_socks_password_only_rejected(self):
        with self.assertRaises(ValueError):
            launch.parse_proxy('socks5://:dummy@host')

    def test_zero_port_not_silently_replaced(self):
        try:
            result = launch.parse_proxy('host:0')
        except ValueError:
            return
        self.assertEqual(result['server'], 'http://host:0')


class Options(unittest.TestCase):
    def test_defaults(self):
        with patch.object(os, 'geteuid', return_value=1001, create=True):
            options = launch.build_launch_kwargs()
        self.assertEqual(set(options), {'args', 'headless', 'ignore_default_args', 'no_viewport'})
        self.assertIs(options['headless'], False)
        self.assertIs(options['no_viewport'], True)
        self.assertNotIn('--no-sandbox', options['args'])

    def test_root(self):
        with patch.object(os, 'geteuid', return_value=0, create=True):
            self.assertEqual(launch.build_launch_kwargs()['args'].count('--no-sandbox'), 1)

    def test_no_geteuid(self):
        with patch.object(launch, 'os', object()):
            self.assertNotIn('--no-sandbox', launch.build_launch_kwargs()['args'])

    def test_independent_mutables(self):
        first = launch.build_launch_kwargs(proxy='host')
        second = launch.build_launch_kwargs(proxy='host')
        for key in ('args', 'ignore_default_args', 'proxy'):
            self.assertIsNot(first[key], second[key])

    def test_concurrent_builds(self):
        names = [f'host{index}' for index in range(32)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(launch.build_launch_kwargs, names))
        self.assertEqual([item['proxy']['server'] for item in results],
                         [f'http://{name}:8080' for name in names])

    def test_invalid_proxy(self):
        with self.assertRaises(ValueError):
            launch.build_launch_kwargs(proxy='bad://host')


class Arguments(Sandbox):
    def test_defaults(self):
        with patch.object(sys, 'argv', ['launch']):
            self.assertEqual(vars(launch.parse_args()), dict(
                profile=os.path.join(os.environ['HOME'], '.agent-headed-browser/profile'),
                proxy='', url='about:blank', screenshot='', locale='', timezone='', executable='',
                check_ip=False, json=False, hold=0, ignore_https_errors=False, headless=False,
                launch_timeout=30000, navigation_timeout=60000))

    def test_last_value_wins(self):
        with patch.object(sys, 'argv', ['launch', '--hold', '1', '--hold=3']):
            self.assertEqual(launch.parse_args().hold, 3)

    def test_invalid_arguments(self):
        for args in [('--unknown',), ('--profile',), ('--hold', '1.5'), ('--check-ip=no',)]:
            with self.subTest(args=args), self.assertRaises(SystemExit) as stopped:
                self.invoke(*args)
            self.assertEqual(stopped.exception.code, 2)
        self.factory.assert_not_called()

    def test_help(self):
        with self.assertRaises(SystemExit) as stopped:
            self.invoke('--help')
        self.assertEqual(stopped.exception.code, 0)
        self.assertIn('--check-ip', self.stdout.getvalue())
        self.factory.assert_not_called()
