#!/usr/bin/env python3
"""有头浏览器启动器：持久化档案 + 可选代理出口 + 自检。

给智能体用：真窗口（headed）启动 Chromium，登录态存在 profile 目录里，
下次复开免登录；--proxy 把流量走本地 SOCKS/HTTP 端口（家宽节点经
mihomo/sing-box 转出来的本地端口就是这个形态）。

用法示例：
  python3 launch.py --url https://example.com --screenshot shot.png
  python3 launch.py --proxy socks5://127.0.0.1:1080 --check-ip
  xvfb-run -a python3 launch.py --url https://example.com   # 无显示器时

依赖：pip install playwright && playwright install chromium
（或用系统 Chromium：--executable /usr/bin/chromium）
"""
import argparse
import json
import os
import sys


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
                   help="打开 ip-api.com 查出口 IP/地区/是否机房，并打印自检结果")
    p.add_argument("--hold", type=int, default=0,
                   help="页面打开后保持窗口的秒数（人工接管登录时用，如 --hold 300）")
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

    if not args.headless and not os.environ.get("DISPLAY") and sys.platform.startswith("linux"):
        print("提示：没有 DISPLAY，有头窗口起不来。用 xvfb-run -a 包一层再跑，"
              "或加 --headless（不推荐，风控墙会认）。", file=sys.stderr)
        return 2

    os.makedirs(args.profile, exist_ok=True)
    launch_kwargs = {
        "headless": args.headless,
        # 去掉自动化标记：否则有头窗口里 navigator.webdriver 仍为 true
        "ignore_default_args": ["--enable-automation"],
        "args": (["--no-sandbox"] if os.geteuid() == 0 else [])
        + ["--disable-blink-features=AutomationControlled"],
    }
    if args.proxy:
        from urllib.parse import urlparse, unquote
        u = urlparse(args.proxy)
        proxy = {"server": f"{u.scheme}://{u.hostname}:{u.port}"}
        if u.username:
            proxy["username"] = unquote(u.username)
        if u.password:
            proxy["password"] = unquote(u.password)
        launch_kwargs["proxy"] = proxy
    if args.locale:
        launch_kwargs["locale"] = args.locale
    if args.timezone:
        launch_kwargs["timezone_id"] = args.timezone
    if args.executable:
        launch_kwargs["executable_path"] = args.executable
    if args.ignore_https_errors:
        launch_kwargs["ignore_https_errors"] = True

    with sync_playwright() as pw:
        try:
            ctx = pw.chromium.launch_persistent_context(args.profile, **launch_kwargs)
        except Exception as e:
            msg = str(e)
            if "SingletonLock" in msg or "already in use" in msg or "profile" in msg.lower():
                print("档案被占用或留了锁：先确认没有别的 Chromium 在用这个 profile，"
                      "再删掉 profile 里的 SingletonLock 文件重试。", file=sys.stderr)
            print(f"启动失败：{msg[:500]}", file=sys.stderr)
            return 1

        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(args.url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"打开页面失败：{str(e)[:300]}", file=sys.stderr)
            print("先验代理通不通：curl -x <代理地址> http://ip-api.com/json/",
                  file=sys.stderr)
            ctx.close()
            return 1

        # 自检：UA / 语言 / 时区 / webdriver 标记
        info = page.evaluate("""() => ({
            ua: navigator.userAgent,
            language: navigator.language,
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
            webdriver: navigator.webdriver,
            platform: navigator.platform,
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
                    "http://ip-api.com/json/?fields=status,country,regionName,city,isp,proxy,hosting,query",
                    wait_until="domcontentloaded", timeout=30000)
                data = json.loads(resp.text())
                print("== 出口 IP ==")
                print(json.dumps(data, ensure_ascii=False, indent=2))
                if data.get("hosting"):
                    print("警告：出口被判定为机房 IP（hosting=true），不是住宅出口。")
                if data.get("proxy"):
                    print("提示：出口被标记 proxy=true，部分站点会加严验证。")
            except Exception as e:
                print(f"出口 IP 查询失败：{e}", file=sys.stderr)
            ip_page.close()

        if args.screenshot:
            page.screenshot(path=args.screenshot)
            print(f"截图已存：{args.screenshot}")

        if args.hold > 0:
            print(f"窗口保持 {args.hold} 秒，人工操作完关窗口或等它自己关。")
            page.wait_for_timeout(args.hold * 1000)

        ctx.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
