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
import re
import sys
from contextlib import contextmanager
from urllib.parse import urlparse, unquote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_PORTS = {"socks5": 1080, "http": 8080, "https": 8080}
LOCALE_RE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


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
    if u.path not in ("", "/") or u.query or u.fragment:
        raise ValueError("代理地址不要带路径/查询/片段，形如 socks5://127.0.0.1:1080")
    if u.password and not u.username:
        raise ValueError("代理地址有密码没账号，形如 http://user:pass@127.0.0.1:7890")
    if scheme == "socks5" and (u.username or u.password):
        raise ValueError(
            "Chromium 不支持带账号密码的 SOCKS5 代理。改法：让本地内核"
            "（mihomo 等）接这个上游、转出一个无认证的本地 SOCKS 端口，"
            "浏览器挂本地端口；或换 HTTP 代理（支持账密）。")
    try:
        port = u.port
    except ValueError:
        raise ValueError(
            "代理端口不合法（1 到 65535 的整数），形如 socks5://127.0.0.1:1080") from None
    if port == 0:
        raise ValueError("代理端口不能为 0，写实际端口或省略用默认端口")
    host = u.hostname
    if ":" in host:  # IPv6
        host = f"[{host}]"
    proxy = {"server": f"{scheme}://{host}:{port or DEFAULT_PORTS[scheme]}"}
    if u.username:
        proxy["username"] = unquote(u.username)
    if u.password:
        proxy["password"] = unquote(u.password)
    return proxy


def build_launch_kwargs(proxy="", locale="", timezone="", executable="",
                        headless=False, ignore_https_errors=False):
    kwargs = {
        "headless": headless,
        # 关自动化开关：否则有头窗口里 navigator.webdriver 仍为 true（不等于不可识别）
        "ignore_default_args": ["--enable-automation"],
        "args": (["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else [])
        + ["--disable-blink-features=AutomationControlled",
           # WebRTC 不许绕过代理直连 UDP 泄漏真实 IP
           "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
        "no_viewport": True,  # 用真窗口尺寸，不用 Playwright 默认视口
    }
    if locale and not LOCALE_RE.fullmatch(locale):
        raise ValueError(
            f"locale 格式不合法：{locale}；请使用 BCP47 语言标签，如 zh-CN、ja-JP 或 en")
    if timezone:
        try:
            ZoneInfo(timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError(
                f"时区不合法：{timezone}；请使用有效 IANA 时区，如 Asia/Tokyo。"
                "部分平台需要安装 tzdata 包后才能识别时区。") from None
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


def redact_proxy(raw):
    """自检输出用的代理显示：只留协议/主机/端口，账密永不打印。"""
    if not raw:
        return "直连"
    try:
        parsed = parse_proxy(raw)
    except ValueError:
        return "（代理地址不合法，已隐藏）"
    suffix = "（含认证，账密已隐藏）" if "username" in parsed or "password" in parsed else ""
    return parsed["server"] + suffix


def prepare_profile(profile):
    """建档案目录并收紧到 700。POSIX 上收紧失败直接抛错中止——
    里面是登录态，静默放行等于把 Cookie 留在别人可读的目录里。"""
    os.makedirs(profile, mode=0o700, exist_ok=True)
    try:
        os.chmod(profile, 0o700)
    except OSError as e:
        if os.name == "posix":
            raise PermissionError(
                f"档案目录权限收紧到 700 失败：{profile}（{e}）。"
                "先修好该目录权限再启动，不要带着可被他人读取的登录态跑。") from e
        print(f"提示：当前平台不支持 POSIX 700 权限语义，档案目录未收紧：{profile}",
              file=sys.stderr)


@contextmanager
def profile_lock(profile):
    """同一 profile 只许一个本启动器实例在用（flock 独占，非阻塞）。
    无 fcntl 的平台（Windows）降级为提示后放行，靠 Chromium 自身单例锁兜底。"""
    lock_path = os.path.join(profile, ".agent-headed-browser.lock")
    handle = open(lock_path, "a+")
    try:
        try:
            import fcntl
        except ImportError:
            print("提示：当前平台无 flock，档案互斥锁未生效；"
                  "请自行保证同一 profile 同时只开一个浏览器。", file=sys.stderr)
            yield
            return
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(
                f"档案正在被本启动器使用：{profile}；等另一个实例退出后重试。") from exc
        try:
            yield
        finally:
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
    finally:
        handle.close()


def open_headed_context(pw, profile, launch_timeout=None, **kwargs):
    """打开持久化档案的有头上下文。档案目录权限收紧到 700（里面是登录态）。
    launch_timeout 为毫秒，None 用 Playwright 默认。上下文归调用方关闭。"""
    options = build_launch_kwargs(**kwargs)
    if launch_timeout is not None:
        options["timeout"] = launch_timeout
    prepare_profile(profile)
    return pw.chromium.launch_persistent_context(profile, **options)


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
    p.add_argument("--json", action="store_true",
                   help="以 JSON 格式输出结构化自检报告")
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
    p.add_argument("--launch-timeout", type=int, default=30000,
                   help="浏览器启动超时毫秒数（默认 30000）")
    p.add_argument("--navigation-timeout", type=int, default=60000,
                   help="页面导航超时毫秒数（默认 60000）")
    args = p.parse_args()
    if args.hold < 0:
        p.error("--hold 不能为负数（0 表示不等待）")
    if args.launch_timeout <= 0 or args.navigation_timeout <= 0:
        p.error("--launch-timeout / --navigation-timeout 必须为正数毫秒")
    if args.locale and not LOCALE_RE.fullmatch(args.locale):
        p.error(f"locale 格式不合法：{args.locale}；请使用 BCP47 语言标签，如 zh-CN、ja-JP 或 en")
    if args.timezone:
        try:
            ZoneInfo(args.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            p.error(
                f"时区不合法：{args.timezone}；请使用有效 IANA 时区，如 Asia/Tokyo。"
                "部分平台需要安装 tzdata 包后才能识别时区。")
    return args


def _launch_error(exc, profile):
    """把启动异常分类成可执行的修复提示；无法分类返回空串。"""
    low = str(exc).lower()
    if "singletonlock" in low or "already in use" in low:
        return (f"档案被占用或留了锁：{profile}。先正常关闭使用该 profile 的浏览器，"
                "确认相关 Chromium 进程已退出后，再检查并移除残留的 "
                "SingletonLock。不要在进程运行时删锁。")
    if "executable" in low:
        return ("Chromium 不可用：运行 playwright install chromium，"
                "或用 --executable 指定已安装的 Chromium。")
    if "timeout" in low or "timed out" in low:
        return ("浏览器启动超时：检查 --executable、显示服务与 profile 权限，"
                "或用 --launch-timeout 增大上限。")
    if "address already in use" in low or "failed to bind" in low:
        return "浏览器调试端口冲突：关闭残留 Chromium 后重试。"
    return ""


def main():
    args = parse_args()
    report = {
        "ok": False,
        "exit_code": 0,
        "profile": args.profile,
        "proxy": redact_proxy(args.proxy),
        "url": args.url,
        "title": None,
        "browser": None,
        "ip": None,
        "ip_ok": None,
        "screenshot": None,
        "errors": [],
    }

    def emit(code):
        report["exit_code"] = code
        report["ok"] = code == 0
        if args.json:
            print(json.dumps(report, ensure_ascii=False))
        return code

    def say(message, error=False):
        print(message, file=sys.stderr if args.json or error else sys.stdout)

    def fail(message, code=1, advisory=False):
        # advisory=True 的警告在人类模式仍打 stdout（与旧版一致），--json 下 say() 自动转 stderr
        report["errors"].append(message)
        say(message, error=not advisory)
        return code

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        fail("缺依赖：pip install playwright && playwright install chromium")
        return emit(2)

    if not args.headless and sys.platform.startswith("linux") \
            and not os.environ.get("DISPLAY"):
        fail("提示：没有 DISPLAY，有头窗口起不来。用 xvfb-run -a 包一层再跑，"
             "或加 --headless（不推荐，风控墙会认）。")
        return emit(2)

    try:
        launch_kwargs = build_launch_kwargs(
            proxy=args.proxy, locale=args.locale, timezone=args.timezone,
            executable=args.executable, headless=args.headless,
            ignore_https_errors=args.ignore_https_errors)
    except ValueError as e:
        fail(f"代理地址不对：{e}")
        return emit(2)

    exit_code = 0
    launch_kwargs["timeout"] = args.launch_timeout
    ctx = None
    lock = None
    try:
        with sync_playwright() as pw:
            try:
                prepare_profile(args.profile)
            except OSError as e:
                fail(f"档案目录准备失败：{e}")
                exit_code = 2
            if exit_code == 0:
                try:
                    lock = profile_lock(args.profile)
                    lock.__enter__()
                except (OSError, RuntimeError) as e:
                    fail(str(e))
                    exit_code = 1
            if exit_code == 0:
                try:
                    ctx = pw.chromium.launch_persistent_context(args.profile, **launch_kwargs)
                except Exception as e:
                    hint = _launch_error(e, args.profile)
                    if hint:
                        say(hint, error=True)
                    fail(f"启动失败：{str(e)[:500]}")
                    exit_code = 1

            if ctx is not None:
                try:
                    page = ctx.pages[0] if ctx.pages else ctx.new_page()
                    page_ok = False
                    try:
                        page.goto(args.url, wait_until="domcontentloaded", timeout=args.navigation_timeout)
                    except Exception as e:
                        fail(f"打开页面失败：{str(e)[:300]}")
                        say("先验代理通不通：curl -x socks5h://127.0.0.1:1080 "
                            "http://ip-api.com/json/（端口换成你的）", error=True)
                        exit_code = 1

                    if exit_code == 0:
                        try:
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
                            title = page.title()
                            report["browser"] = info
                            report["url"] = page.url
                            report["title"] = title
                            say("== 浏览器自检 ==")
                            say(json.dumps(info, ensure_ascii=False, indent=2))
                            say(f"profile: {args.profile}")
                            say(f"proxy: {redact_proxy(args.proxy)}")
                            say(f"url: {page.url}  title: {title}")
                            page_ok = True
                        except Exception as e:
                            fail(f"浏览器页面信息读取失败：{str(e)[:300]}")
                            exit_code = 1

                    if args.check_ip and exit_code == 0:
                        ip_page = None
                        try:
                            ip_page = ctx.new_page()
                            resp = ip_page.goto(
                                "http://ip-api.com/json/?fields=status,country,regionName,"
                                "city,isp,proxy,hosting,timezone,query",
                                wait_until="domcontentloaded", timeout=min(args.navigation_timeout, 30000))
                            data = json.loads(resp.text())
                            report["ip"] = data
                            say("== 出口 IP ==")
                            say(json.dumps(data, ensure_ascii=False, indent=2))
                            if data.get("status") != "success":
                                fail("出口 IP 查询没成功，自检不算过。")
                                exit_code = 1
                            elif not isinstance(data.get("hosting"), bool):
                                fail("出口 IP 查询未返回有效 hosting 字段，自检不算过。")
                                exit_code = 1
                            elif data["hosting"]:
                                fail("警告：出口被判定为机房 IP（hosting=true），不是住宅出口。", advisory=True)
                                exit_code = 1
                            if data.get("proxy"):
                                say("提示：出口被标记 proxy=true，部分站点会加严验证。")
                            report["ip_ok"] = (
                                data.get("status") == "success"
                                and isinstance(data.get("hosting"), bool)
                                and not data["hosting"])
                        except Exception as e:
                            fail(f"出口 IP 查询失败：{e}（ip-api 限流时隔一会儿再查）")
                            report["ip_ok"] = False
                            exit_code = 1
                        finally:
                            if ip_page is not None:
                                try:
                                    ip_page.close()
                                except Exception as e:
                                    say(f"关闭出口查询页面失败：{str(e)[:200]}", error=True)

                    if args.hold > 0 and page_ok:
                        say(f"窗口保持 {args.hold} 秒，人工操作完直接关窗即可，"
                            f"或等它到时自己关。")
                        try:
                            ctx.wait_for_event("close", timeout=args.hold * 1000)
                        except Exception:
                            pass  # 到时未关，走下面正常关闭

                    if args.screenshot and page_ok:
                        try:
                            page.screenshot(path=args.screenshot)
                            report["screenshot"] = args.screenshot
                            say(f"截图已存：{args.screenshot}")
                        except Exception as e:
                            fail(f"截图失败（窗口可能已关）：{str(e)[:200]}")
                            exit_code = 1
                finally:
                    try:
                        ctx.close()
                    except Exception:
                        pass
            if lock is not None:
                lock.__exit__(None, None, None)
    except Exception as e:
        fail(f"启动失败：{str(e)[:500]}")
        exit_code = 1
    return emit(exit_code)


if __name__ == "__main__":
    sys.exit(main())
