import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from launch import parse_proxy

def test_socks5h_normalized():
    assert parse_proxy("socks5h://127.0.0.1:1080")["server"] == "socks5://127.0.0.1:1080"

def test_no_scheme_no_port():
    assert parse_proxy("127.0.0.1")["server"] == "http://127.0.0.1:8080"

def test_ipv6():
    assert parse_proxy("socks5://[::1]:1080")["server"] == "socks5://[::1]:1080"

def test_http_auth():
    p = parse_proxy("http://user:pass@127.0.0.1:7890")
    assert p["username"] == "user" and p["password"] == "pass"

def test_socks_auth_rejected():
    try:
        parse_proxy("socks5://user:pass@127.0.0.1:1080")
        assert False
    except ValueError:
        pass
