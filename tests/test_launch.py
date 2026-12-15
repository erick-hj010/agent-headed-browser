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


    def test_proxy_path_query_fragment_rejected(self):
        for raw in ("http://127.0.0.1:7890/path", "http://127.0.0.1:7890/?x=1",
                    "http://127.0.0.1:7890/#frag"):
            with self.assertRaises(ValueError):
                parse_proxy(raw)
        assert parse_proxy("http://127.0.0.1:7890/")["server"] == "http://127.0.0.1:7890"

    def test_password_without_username_rejected(self):
        with self.assertRaises(ValueError):
            parse_proxy("http://:pass@127.0.0.1:7890")

    def test_bad_port_rejected_with_chinese_hint(self):
        for raw in ("http://127.0.0.1:99999", "http://127.0.0.1:abc"):
            with self.assertRaises(ValueError) as caught:
                parse_proxy(raw)
            assert "代理端口不合法" in str(caught.exception)


if __name__ == '__main__':
    unittest.main()
