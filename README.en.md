# agent-headed-browser: Headed Browser + Residential Exit

[简体中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

**Let your agent use a real browser window through a residential IP.** Headless browsers can hit verification walls, and datacenter IPs can hit risk controls. Combining a headed browser, persistent profile and residential exit can reduce these interruptions. It cannot guarantee access to any site; see the boundaries below. It pairs with [vpngate-auto-sub](https://github.com/erick-hj010/vpngate-auto-sub): install the residential exit first, then this browser skill.

```bash
npx skills add erick-hj010/agent-headed-browser
```

Install it in Muse / Claude Code / Codex / Cursor / Gemini CLI or another skill-capable agent. Ask it to set up the headed browser with the residential exit. It installs Playwright, connects the proxy, creates a profile, and checks the setup. You enter account credentials yourself at login.

## Why headless browsers get blocked

Headless browsers lack a real window and can expose automation signals; their traffic may also come from a datacenter, and ephemeral sessions lose login state. Sites may respond with challenges, extra verification, or rejection.

This skill combines:

- **A real headed window:** Chromium renders normally; on a display-less machine use Xvfb. It turns off Chromium's built-in automation switches (`--enable-automation`/`AutomationControlled`, so `navigator.webdriver` is not true). No stealth plugin is used to fake fingerprints; this removes one obvious marker, it does not make automation undetectable or guarantee passing any site's checks.
- **A persistent profile:** Login state stays in the profile and is available on relaunch.
- **A residential exit:** Traffic uses a household broadband IP. Align locale, timezone, and IP country.

Follow human-paced operation rules: pause between actions, keep the exit fixed, and stop if a challenge appears. Account safety comes first; this is not for bulk automation.

## Pair with the residential-exit skill

```bash
npx skills add erick-hj010/vpngate-auto-sub   # 先装：日韩家宽住宅出口
npx skills add erick-hj010/agent-headed-browser  # 再装：有头浏览器走这个出口
```

The residential skill turns volunteer household nodes into a subscription or pinned entry. mihomo/sing-box exposes it as a local SOCKS port for the browser. If you already have a residential proxy, enter its address directly; the paired skill is optional.

## Try it manually

```bash
python3 -m venv ~/.agent-headed-browser/venv
~/.agent-headed-browser/venv/bin/pip install playwright
~/.agent-headed-browser/venv/bin/playwright install chromium

# 自检：出口 IP、语言、时区、webdriver 标记一次看清
xvfb-run -a ~/.agent-headed-browser/venv/bin/python3 scripts/launch.py \
  --profile ~/.agent-headed-browser/profiles/demo \
  --proxy socks5://127.0.0.1:1080 --locale ja-JP --timezone Asia/Tokyo \
  --url https://example.com --check-ip --screenshot check.png
```

When `hosting=false`, `proxy=false`, the country is correct, and locale/timezone align, the profile is ready for login. Sanitized example:

```
== 浏览器自检 ==
{ "language": "ja-JP", "timezone": "Asia/Tokyo", "webdriver": false, ... }
== 出口 IP ==
{ "country": "Japan", "hosting": false, "proxy": false, ... }
```

Complete setup steps, human-pace rules, and troubleshooting are in [SKILL.md](SKILL.md), written for the agent to follow.

For machine-readable output add `--json`: stdout carries exactly one JSON
object (`ok`/`exit_code`/`browser`/`ip`/`ip_ok`/`screenshot`/`errors`,
proxy credentials redacted), human hints move to stderr, exit codes unchanged.
`--locale` (BCP 47 shape) and `--timezone` (IANA name) are validated before
launch; a typo exits with code 2 instead of opening the browser misaligned.

## How it differs from similar options

| Option | Approach | Difference |
|---|---|---|
| Stealth plugin | Patches JS signals such as webdriver/Canvas | Patches can conflict with rendering and do not solve datacenter IPs or lost login state |
| Commercial fingerprint browser | Isolated multi-profile environments and account matrices | Paid seats and multi-account operations are excessive for a personal agent |
| This skill | Real headed window + persistent profile + local residential proxy + human pace | Open source, no software fee, for low-frequency use of a small number of the owner's accounts; no bulk activity |

## Boundaries and security

Use only your own accounts. No bulk signup, account rotation, or engagement inflation. Do not use volunteer residential nodes for important accounts such as payments, primary email, or assets; use your own network. Enter passwords yourself when possible. If you explicitly authorize the agent to enter one, it appears in the session context but is not written to disk or repeated. The profile contains login cookies and is equivalent to credentials: the script restricts permissions to 700. Do not put profiles in public repositories or share them. This repository contains only scripts and methods, no node data, accounts, or telemetry.

You can also run `git clone` on this repository and follow `SKILL.md` without the skills CLI.

## More Agent Skills

- [vpngate-auto-sub](https://github.com/erick-hj010/vpngate-auto-sub) — Japan/Korea residential exit paired with this browser skill
- [agent-temp-mail](https://github.com/erick-hj010/agent-temp-mail) — create test inboxes and extract codes
- [muse-self-guide](https://github.com/erick-hj010/muse-self-guide) — Muse guide; optional skill pack includes this skill

MIT License.
