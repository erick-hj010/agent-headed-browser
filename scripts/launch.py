#!/usr/bin/env python3
"""有头浏览器启动器：持久化档案 + 可选代理出口 + 自检。

给智能体用：真窗口（headed）启动 Chromium，登录态存在 profile 目录里，
下次复开免登录；--proxy 把流量走本地 SOCKS/HTTP 端口（家宽节点经
mihomo 转出来的本地端口就是这个形态）。

用法示例：
  python3 launch.py --url https://example.com --screenshot shot.png
  python3 launch.py --proxy socks5://127.0.0.1:1080 --check-ip --url https://example.com
  xvfb-run -a python3 launch.py --url https://example.com   # 无显示器时

依赖：pip install playwright && playwright install chromium
（或用系统 Chromium：--executable /usr/bin/chromium）

智能体写自己的操作脚本时，import 本文件的 open_headed_context()，
不要手写 launch 参数——自动化标记、WebRTC、档案权限这些都在里面。
"""
import argparse
import json
import os
import sys
from urllib.parse import urlparse, unquote

DEFAULT_PORTS = {"socks5": 1080, "http": 8080, "https": 8080}


def parse_proxy(raw):
    """把代理地址解析成 Playwright proxy dict；不合法抛 ValueError 并说明改法。"""
    if "://" not in raw:
        raw = "http://" + raw
    u = urlparse(raw)
    scheme = u.scheme.lower()
    if scheme == "socks5h":
        scheme = "socks5"  # Playwright/Chromium 用 socks5 即远端解析 DNS
    if scheme not in DEFAULT_PORTS:
        raise ValueError(f"不支持的代理协议 {u.scheme}，用 socks5:// 或 http://")
    if not u.hostname:
        raise ValueError("代理地址缺主机名，形如 socks5://127.0.0.1:1080")
    if scheme == "socks5" and u.username:
        raise ValueError(
            "Chromium 不支持带账号密码的 SOCKS5 代理。改法：让本地内核"
            "（mihomo 等）接这个上游、转出一个无认证的本地 SOCKS 端口，"
            "浏览器挂本地端口；或换 HTTP 代理（支持账密）。")
    host = u.hostname
    if ":" in host:  # IPv6
        host = f"[{host}]"
    proxy = {"server": f"{scheme}://{host}:{u.port or DEFAULT_PORTS[scheme]}"}
    if u.username:
        proxy["username"] = unquote(u.username)
    if u.password:
        proxy["password"] = unquote(u.password)
    return proxy


def build_launch_kwargs(proxy="", locale="", timezone="", executable="",
                        headless=False, ignore_https_errors=False):
    kwargs = {
        "headless": headless,
        # 去掉自动化标记：否则有头窗口里 navigator.webdriver 仍为 true
        "ignore_default_args": ["--enable-automation"],
        "args": (["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else [])
        + ["--disable-blink-features=AutomationControlled",
           # WebRTC 不许绕过代理直连 UDP 泄漏真实 IP
           "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
        "no_viewport": True,  # 用真窗口尺寸，不用 Playwright 默认视口
    }
    if proxy:
        kwargs["proxy"] = parse_proxy(proxy)
    if locale:
        kwargs["locale"] = locale
    if timezone:
        kwargs["timezone_id"] = timezone
    if executable:
        kwargs["executable_path"] = executable
    if ignore_https_errors:
        kwargs["ignore_https_errors"] = True
    return kwargs


def open_headed_context(pw, profile, **kwargs):
    """打开持久化档案的有头上下文。档案目录权限收紧到 700（里面是登录态）。"""
    os.makedirs(profile, exist_ok=True)
    try:
        os.chmod(profile, 0o700)
    except OSError:
        pass
    return pw.chromium.launch_persistent_context(
        profile, **build_launch_kwargs(**kwargs))


def parse_args():
    p = argparse.ArgumentParser(description="有头浏览器 + 持久化档案 + 代理出口自检")
    p.add_argument("--profile", default=os.path.expanduser("~/.agent-headed-browser/profile"),
                   help="持久化档案目录（登录态存这里，默认 ~/.agent-headed-browser/profile）")
    p.add_argument("--proxy", default="",
                   help="代理地址，如 socks5://127.0.0.1:1080 或 http://127.0.0.1:7890；留空直连")
    p.add_argument("--url", default="about:blank", help="打开的页面（默认 about:blank）")
    p.add_argument("--screenshot", default="", help="截图保存路径（PNG）")
    p.add_argument("--locale", default="", help="浏览器语言，如 ja-JP / ko-KR / zh-CN；应与出口地区对齐")
    p.add_argument("--timezone", default="", help="时区，如 Asia/Tokyo / Asia/Seoul；应与出口地区对齐")
    p.add_argument("--executable", default="", help="系统 Chromium 可执行文件路径；留空用 Playwright 自带")
    p.add_argument("--check-ip", action="store_true",
                   help="查出口 IP/地区/是否机房并打印自检；查询失败或机房出口返回非零码")
    p.add_argument("--hold", type=int, default=0,
                   help="页面打开后保持窗口的秒数（人工接管登录时用，如 --hold 300；"
                        "提前关窗也算正常结束）")
    p.add_argument("--ignore-https-errors", action="store_true",
                   help="忽略证书错误（仅限自建预发环境自签证书时用，正式站点不要开）")
    p.add_argument("--headless", action="store_true",
                   help="无头模式（仅调试用；正式操作站点请用有头，风控墙认这个）")
    return p.parse_args()


def main():
    args = parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("缺依赖：pip install playwright && playwright install chromium", file=sys.stderr)
        return 2

    if not args.headless and sys.platform.startswith("linux") \
            and not os.environ.get("DISPLAY"):
        print("提示：没有 DISPLAY，有头窗口起不来。用 xvfb-run -a 包一层再跑，"
              "或加 --headless（不推荐，风控墙会认）。", file=sys.stderr)
        return 2

    try:
        launch_kwargs = build_launch_kwargs(
            proxy=args.proxy, locale=args.locale, timezone=args.timezone,
            executable=args.executable, headless=args.headless,
            ignore_https_errors=args.ignore_https_errors)
    except ValueError as e:
        print(f"代理地址不对：{e}", file=sys.stderr)
        return 2

    exit_code = 0
    with sync_playwright() as pw:
        os.makedirs(args.profile, exist_ok=True)
        try:
            os.chmod(args.profile, 0o700)
        except OSError:
            pass
        try:
            ctx = pw.chromium.launch_persistent_context(args.profile, **launch_kwargs)
        except Exception as e:
            msg = str(e)
            if "SingletonLock" in msg or "already in use" in msg:
                print("档案被占用或留了锁：先确认没有别的 Chromium 在用这个 profile，"
                      "再删掉 profile 里的 SingletonLock 文件重试。", file=sys.stderr)
            print(f"启动失败：{msg[:500]}", file=sys.stderr)
            return 1

        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            try:
                page.goto(args.url, wait_until="domcontentloaded", timeout=60000)
            except Exception as e:
                print(f"打开页面失败：{str(e)[:300]}", file=sys.stderr)
                print("先验代理通不通：curl -x socks5h://127.0.0.1:1080 "
                      "http://ip-api.com/json/（端口换成你的）", file=sys.stderr)
                return 1

            info = page.evaluate("""() => ({
                ua: navigator.userAgent,
                language: navigator.language,
                languages: navigator.languages,
                timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
                webdriver: navigator.webdriver,
                platform: navigator.platform,
                outer: [window.outerWidth, window.outerHeight],
                inner: [window.innerWidth, window.innerHeight],
            })""")
            print("== 浏览器自检 ==")
            print(json.dumps(info, ensure_ascii=False, indent=2))
            print(f"profile: {args.profile}")
            print(f"proxy: {args.proxy or '直连'}")
            print(f"url: {page.url}  title: {page.title()}")

            if args.check_ip:
                ip_page = ctx.new_page()
                try:
                    resp = ip_page.goto(
                        "http://ip-api.com/json/?fields=status,country,regionName,"
                        "city,isp,proxy,hosting,timezone,query",
                        wait_until="domcontentloaded", timeout=30000)
                    data = json.loads(resp.text())
                    print("== 出口 IP ==")
                    print(json.dumps(data, ensure_ascii=False, indent=2))
                    if data.get("status") != "success":
                        print("出口 IP 查询没成功，自检不算过。", file=sys.stderr)
                        exit_code = 1
                    elif data.get("hosting"):
                        print("警告：出口被判定为机房 IP（hosting=true），不是住宅出口。")
                        exit_code = 1
                    if data.get("proxy"):
                        print("提示：出口被标记 proxy=true，部分站点会加严验证。")
                except Exception as e:
                    print(f"出口 IP 查询失败：{e}（ip-api 限流时隔一会儿再查）",
                          file=sys.stderr)
                    exit_code = 1
                finally:
                    ip_page.close()

            if args.hold > 0:
                print(f"窗口保持 {args.hold} 秒，人工操作完直接关窗即可，"
                      f"或等它到时自己关。")
                try:
                    ctx.wait_for_event("close", timeout=args.hold * 1000)
                except Exception:
                    pass  # 到时未关，走下面正常关闭

            if args.screenshot:
                try:
                    page.screenshot(path=args.screenshot)
                    print(f"截图已存：{args.screenshot}")
                except Exception as e:
                    print(f"截图失败（窗口可能已关）：{str(e)[:200]}", file=sys.stderr)
        finally:
            try:
                ctx.close()
            except Exception:
                pass
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
