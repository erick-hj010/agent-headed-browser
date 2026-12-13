import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock, Mock, patch


OUTPUT = Path(__file__).resolve().parents[1]
SOURCE = OUTPUT / 'scripts/launch.py'
CODE = compile(SOURCE.read_bytes(), str(SOURCE), 'exec')
launch = ModuleType('launch')
launch.__file__ = str(SOURCE)
exec(CODE, vars(launch))


class Sandbox(unittest.TestCase):
    def setUp(self):
        home = self.enterContext(tempfile.TemporaryDirectory())
        self.profile = Path(home) / '嵌套 目录' / 'profile'
        self.enterContext(patch.dict(os.environ, {'HOME': home, 'DISPLAY': ':mock'}, clear=True))
        self.enterContext(patch.object(sys, 'platform', 'linux'))
        for target in ('socket.getaddrinfo', 'socket.socket.connect', 'socket.socket.connect_ex',
                       'subprocess.Popen', 'os.system'):
            blocked = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(blocked.assert_not_called)
        self.stdout = self.enterContext(redirect_stdout(io.StringIO()))
        self.stderr = self.enterContext(redirect_stderr(io.StringIO()))
        self.manager = MagicMock()
        self.browser = self.manager.__enter__.return_value
        self.start = self.browser.chromium.launch_persistent_context
        self.context = self.start.return_value
        self.page = Mock(spec_set=['url', 'goto', 'title', 'evaluate', 'screenshot'])
        self.page.url = 'https://example.invalid/final'
        self.page.title.return_value = '标题'
        self.page.evaluate.return_value = {'language': '中文', 'outer': [800, 600]}
        self.context.pages = [self.page]
        self.ip = self.context.new_page.return_value
        self.body = self.ip.goto.return_value.text
        self.body.return_value = json.dumps({'status': 'success', 'hosting': False, 'proxy': False})
        api = ModuleType('playwright.sync_api')
        api.sync_playwright = self.factory = Mock(return_value=self.manager)
        self.enterContext(patch.dict(sys.modules, {'playwright': ModuleType('playwright'),
                                                  'playwright.sync_api': api}))

    def invoke(self, *args, entry=False):
        with patch.object(sys, 'argv', [str(SOURCE), *args]):
            if entry:
                exec(CODE, {'__name__': '__main__', '__file__': str(SOURCE)})
                self.fail('missing sys.exit')
            return launch.main()

    def check_ip(self, expected):
        self.assertEqual(self.invoke('--check-ip'), expected)
        self.ip.close.assert_called_once_with()
        self.context.close.assert_called_once_with()
        self.manager.__exit__.assert_called_once_with(None, None, None)
