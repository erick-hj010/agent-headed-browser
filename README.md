# agent-headed-browser：有头浏览器＋家宽出口

[简体中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

**让你的智能体用真浏览器窗口、走住宅 IP 操作网站。
无头浏览器撞人机验证墙、机房 IP 撞风控墙——
这套把三样配齐，墙明显变少（不保证任何站点必过，见边界）。
与家宽技能 [vpngate-auto-sub](https://github.com/erick-hj010/vpngate-auto-sub)
配套：家宽供日韩住宅出口，本技能管浏览器，先装家宽再装它。**

```bash
npx skills add erick-hj010/agent-headed-browser
```

装进 Muse / Claude Code / Codex / Cursor / Gemini CLI 等支持 skill 的智能体。
然后对她说一句「照这个技能给我把有头浏览器配上家宽出口」，
她自己装 Playwright、接代理、建档案、自检，
只在登录那一步需要你亲手输一次账号。

## 为什么无头浏览器老被拦

智能体默认用无头浏览器：没有真窗口，指纹一眼假，
出口还是机房 IP，登录态每次清零。
站点风控看到的是「一台机房里的机器人刚注册完就登录」，
验证题、二次验证、直接拒绝，轮着来。

这套技能三样配齐：

- **有头真窗口**：真 Chromium 窗口（无显示器用 Xvfb 虚拟屏），
  真实渲染、关掉 Chromium 自带的自动化开关（`--enable-automation`/`AutomationControlled`，使 `navigator.webdriver` 不为 true），不用 stealth 插件伪造指纹；这只是少一个显眼标记，不等于站点识别不出自动化、更不保证过风控；
- **持久化档案**：登录态存在档案目录里，复开免登录，
  在站点眼里是同一个人同一台机器；
- **家宽住宅出口**：流量走家庭宽带 IP，不是机房段，
  语言、时区、IP 国家三者对齐。

再加一套真人节奏规矩：动作带间隔、出口钉死不跳、
验证题出现就停。保号优先，不做批量脚本。

## 与家宽技能配套

本技能管浏览器，出口由家宽技能供：

```bash
npx skills add erick-hj010/vpngate-auto-sub   # 先装：日韩家宽住宅出口
npx skills add erick-hj010/agent-headed-browser  # 再装：有头浏览器走这个出口
```

家宽技能把志愿者家庭宽带节点做成订阅/钉死入口，
经 mihomo/sing-box 转成本地 SOCKS 端口，
本技能的浏览器就挂这个端口。已有现成住宅代理的，
直接填代理地址也能用，不强制配套。

## 手动试一下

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

输出里 `hosting=false`、`proxy=false`、国家对、语言时区对齐，
就可以拿这个档案登录了。自检输出长这样（脱敏示例）：

```
== 浏览器自检 ==
{ "language": "ja-JP", "timezone": "Asia/Tokyo", "webdriver": false, ... }
== 出口 IP ==
{ "country": "Japan", "hosting": false, "proxy": false, ... }
```
完整落地步骤、真人节奏规矩、故障排查表都在 [SKILL.md](SKILL.md)，
那是写给智能体照着执行的。

智能体要机器可读结果时加 `--json`：stdout 只输出一个 JSON 对象
（`ok`/`exit_code`/`browser`/`ip`/`ip_ok`/`screenshot`/`errors` 等字段，
代理账密已脱敏），人类提示改走 stderr，退出码不变。
`--locale`（BCP47 形态）与 `--timezone`（IANA 名）会在启动前校验，
写错直接报错退出 2，不会带着错环境把浏览器开起来。

## 和同类方案的区别

| 方案 | 做法 | 差在哪 |
|---|---|---|
| stealth 插件 | JS 层打补丁改 webdriver/Canvas | 伪造层易和底层渲染打架露破绽，且不管机房 IP 和登录态 |
| 商业指纹浏览器 | 多开隔离环境、批量养号矩阵 | 按席位付费、面向多号运营，对个人智能体过重 |
| 本技能 | 有头真窗口＋持久化档案＋本地住宅代理＋真人节奏 | 开源零软件费，服务单人少量自有账号低频代管，明确不做批量 |

## 边界与安全

只操作自己的账号；不做批量注册、多账号轮换、刷量。
重要账号（支付、主邮箱、资产类）不要走志愿者家宽节点，
用自己的网络。登录优先本人亲手输密码；
授权智能体代填的，密码会进会话上下文，但不落盘、不复述。
档案目录里是登录态 Cookie，等同账号凭证：
脚本自动收紧到 700 权限，不进公开仓库、不外发。
POSIX 上收紧失败直接拒绝启动（有意的：档案不要放在不支持 chmod 的
FAT 等文件系统上，登录态目录不该放那种盘）。
本仓不含任何节点数据、账号或遥测，只有脚本与方法。

也可以不用 skills CLI，直接 `git clone` 本仓照 SKILL.md 做。

## More Agent Skills

- [vpngate-auto-sub](https://github.com/erick-hj010/vpngate-auto-sub) — 日韩家宽住宅出口，本技能的配套出口
- [agent-temp-mail](https://github.com/erick-hj010/agent-temp-mail) — 智能体自己建测试邮箱、提取验证码
- [muse-self-guide](https://github.com/erick-hj010/muse-self-guide) — Muse 自用指南，可选技能包里含本技能

MIT 许可。
