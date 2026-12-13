import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from launch import parse_proxy

import unittest


class ParseProxyLegacy(unittest.TestCase):
    def test_socks5h_normalized(self):
        assert parse_proxy("socks5h://127.0.0.1:1080")["server"] == "socks5://127.0.0.1:1080"

    def test_no_scheme_no_port(self):
        assert parse_proxy("127.0.0.1")["server"] == "http://127.0.0.1:8080"

    def test_ipv6(self):
        assert parse_proxy("socks5://[::1]:1080")["server"] == "socks5://[::1]:1080"

    def test_http_auth(self):
        p = parse_proxy("http://user:pass@127.0.0.1:7890")
        assert p["username"] == "user" and p["password"] == "pass"

    def test_socks_auth_rejected(self):
        try:
            parse_proxy("socks5://user:pass@127.0.0.1:1080")
            assert False
        except ValueError:
            pass



if __name__ == '__main__':
    unittest.main()
