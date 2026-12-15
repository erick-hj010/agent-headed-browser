---
name: agent-headed-browser
description: 给智能体用的有头浏览器操作法。Use when a site blocks headless browsers or datacenter IPs （人机验证、风控墙、地区限制）, when the agent must operate a logged-in account in a real browser window with persistent login state, or when pairing a residential （家宽） exit IP with browser automation. Headed Chromium + persistent profile + local SOCKS/HTTP proxy exit + locale/timezone alignment + human-pace operation rules. 不是批量脚本工具：真人节奏、保号优先。配套家宽技能 vpngate-auto-sub 提供住宅出口。
---

# agent-headed-browser：有头浏览器＋家宽出口

你是安装了这个技能的智能体。这份文件写给你：照着一步步落地，
主人只需要在登录那一步亲手输一次账号（或扫码），其余你办。

## 为什么有头＋家宽

三堵墙，无头浏览器＋机房 IP 过不去：

1. **人机验证墙**：无头模式的指纹（`navigator.webdriver`、缺失的
   插件与字体、异常的渲染路径）一眼被认出，验证题反复弹。
2. **IP 风控墙**：机房 IP 段被整段标记，登录即触发二次验证或直接拒。
   住宅 IP（家庭宽带出口）不在标记段里。
3. **登录态墙**：每次新开无痕会话都要重新登录、重新验证，
   账号在风控眼里像被盗。持久化档案把 Cookie 和登录态存下来，
   复开就是「同一个人同一台机器又来了」。

有头真窗口＋持久化档案＋住宅出口，三样配齐，浏览器在站点眼里
就是一台普通家用电脑。缺一样，效果打折：有头配机房 IP 仍撞 IP 墙，
住宅 IP 配无头仍撞指纹墙。

## 何时用、何时不用

用：

- 站点对无头/机房 IP 弹验证、403、地区限制，普通抓取走不通；
- 要操作主人已登录的账号（发帖、查后台、填表单），且站点风控严；
- 注册/登录类流程，要求出口 IP 与账号地区一致、全程不换 IP。

不用：

- 有公开 API/RSS 的，先走 API，快且稳，浏览器是最后手段；
- 纯静态页面抓取，普通 HTTP 请求就够；
- 批量、并发、多账号轮换操作——这个技能明确不做，
  真人节奏是它的立身之本，批量脚本伤号也违背本技能定位。

## 落地步骤

先定位脚本：`SKILL_DIR` 是本 SKILL.md 所在目录的绝对路径，
始终用 `python3 "$SKILL_DIR/scripts/launch.py"` 调用，
不要假设当前工作目录。

### 第 1 步：装 Playwright 和 Chromium

```bash
python3 -m venv ~/.agent-headed-browser/venv
~/.agent-headed-browser/venv/bin/pip install playwright
~/.agent-headed-browser/venv/bin/playwright install chromium
```

机器上已有系统 Chromium/Chrome 的，可以跳过第二条，
启动时加 `--executable /usr/bin/chromium` 指过去。

Linux 还要补系统库和中日韩字体（缺字体时页面中文是方块，
指纹也露馅）：

```bash
sudo ~/.agent-headed-browser/venv/bin/playwright install-deps chromium
sudo apt install -y fonts-noto-cjk xvfb   # Debian/Ubuntu 口径
```

无显示器的 Linux（服务器、容器）：装 Xvfb，
之后每条启动命令用 `xvfb-run -a -s "-screen 0 1440x900x24"` 包一层，
给窗口一个常见家用分辨率。窗口是真的，只是画在虚拟屏幕上。
macOS/Windows 有真桌面，不用 Xvfb，直接跑。

### 第 2 步：把家宽节点变成浏览器可用的本地代理

浏览器只认本地 SOCKS/HTTP 代理端口。家宽节点（OpenVPN/WireGuard/
订阅节点）先经一个本地内核转成本地端口：

- 已装家宽技能（`npx skills add erick-hj010/vpngate-auto-sub`）的：
  它产出的订阅/钉死入口导入 **mihomo（Clash 内核，≥ 1.19.34**，
  旧版不认 OpenVPN 节点）。家宽主力覆盖日本、韩国两国；
  台湾/香港/美国出口要自备固定住宅代理，本技能的对齐表照用。
  mihomo 最小入站配置（把家宽节点组选为出口）：

  ```yaml
  mixed-port: 1080          # 本地 SOCKS+HTTP 混合端口，只绑本机
  bind-address: 127.0.0.1
  mode: rule
  # proxy-providers / proxies 里放家宽技能产出的订阅或钉死入口，
  # rules 最后一行 MATCH,<家宽节点组名>
  ```

  家宽五种形态里，网关形态有自动钉死入口，注册登录直接选它；
  订阅形态没有钉死入口，登录前在节点组里手动钉一个节点，
  全程不换。钉死入口断了就停，不自动跳到别的 IP；
  节点永久下线时，同国家内重新钉一个再登录，
  不跨国家续登、不在会话中途换。
- 已有现成住宅代理的：直接用它的 SOCKS/HTTP 地址，跳过本步。
- 什么都没有的：先装家宽技能把出口搭好，再回来；
  没有住宅出口时本技能只能解决指纹墙，IP 墙还在，
  要向主人明说这一条，别假装配齐了。

验证代理通不通（在开浏览器之前）：

```bash
curl -x socks5h://127.0.0.1:1080 http://ip-api.com/json/
```

看返回的 `country` 是不是目标国家、`hosting` 是不是 false。
hosting=true 说明出口还是机房，这个节点不能用，换节点。

### 第 3 步：建持久化档案，语言时区与出口对齐

一个账号一个档案目录，目录名用用途命名，不混用：

```bash
mkdir -p ~/.agent-headed-browser/profiles/<用途名>
```

出口在日本，浏览器就说日语、过东京时间；出口在韩国就配韩语首尔。
语言、时区、IP 国家三者对不上，是风控最爱抓的破绽：

| 出口 | --locale | --timezone |
|---|---|---|
| 日本 | ja-JP | Asia/Tokyo |
| 韩国 | ko-KR | Asia/Seoul |
| 台湾 | zh-TW | Asia/Taipei |
| 香港 | zh-HK | Asia/Hong_Kong |
| 美国 | en-US | America/Los_Angeles（按出口州选） |

### 第 4 步：首次启动自检

```bash
xvfb-run -a ~/.agent-headed-browser/venv/bin/python3 "$SKILL_DIR/scripts/launch.py" \
  --profile ~/.agent-headed-browser/profiles/<用途名> \
  --proxy socks5://127.0.0.1:1080 \
  --locale ja-JP --timezone Asia/Tokyo \
  --check-ip --screenshot /tmp/check.png
```

核对输出五项：出口 IP 国家对、`hosting=false`、`proxy=false`、
`language`/`timezone` 与出口一致、`webdriver` 为 false（这只证明自动化开关已关，不证明站点识别不出自动化）。
`--check-ip` 查询失败或出口是机房时脚本返回非零码，
别忽略退出码。
自检要程序判读时加 `--json`：stdout 只出一个 JSON 对象
（`ok`/`exit_code`/`browser`/`ip`/`ip_ok`/`errors`），
按 `ok` 与 `ip_ok` 判过没过，别正则抠人类输出；提示走 stderr。
`--locale`/`--timezone` 写错会在开浏览器前报错退出 2，先改对再跑。
截图打开看一眼，页面正常渲染再往下走。
任一项不对，先修再登录——拿错环境登录一次，
账号就多一条异常记录。

### 第 5 步：登录（主人亲手，或主人授权你填）

```bash
xvfb-run -a ~/.agent-headed-browser/venv/bin/python3 "$SKILL_DIR/scripts/launch.py" \
  --profile ~/.agent-headed-browser/profiles/<用途名> \
  --proxy socks5://127.0.0.1:1080 --locale ja-JP --timezone Asia/Tokyo \
  --url <登录页> --hold 300
```

窗口保持 5 分钟，主人在窗口里完成登录（输密码、扫码、过验证）。
登录成功后关窗口，登录态已落在档案里。
下次同档案复开，直接是登录状态，不用再登。
注意 `--hold` 是前台命令：主人操作慢就把秒数给足，
或放后台跑，别让命令超时把窗口杀了。

浏览器在无显示器服务器上、主人够不着窗口时，三条路选一：

1. **本地登录迁档案**（推荐）：在主人自己电脑上用同一套
   档案目录登录好，加密打包传到服务器解开。注意跨系统
   （如 macOS→Linux）Cookie 加密方式不同，可能迁过去就失效，
   失效就走下面两条。
2. **扫码截图回传**：站点支持扫码登录的，你截图发主人，
   他手机扫码确认，你这边等登录态落档案。
3. **SSH 隧道 + VNC**：服务器上 x11vnc 只绑 127.0.0.1，
   主人经 SSH 隧道连进来操作窗口。用完关 VNC，不对公网开。

密码优先主人亲手输。主人明确授权你代填的，
他当次给的密码会进你们的会话上下文——这是事实，不装不存在；
填完不落盘、不复述、不进任何文件。

### 第 6 步：日常操作——真人节奏规矩

这是保号的核心，条条照做：

1. **一个档案只伺候一个账号**，不串号、不共用。
2. **出口钉死**：同一账号永远同一国家出口，最好同一入口；
   今天日本明天韩国，等于自报异常。
3. **动作带间隔**：点击、翻页、提交之间留 1–3 秒随机停顿，
   不连点、不瞬移；表单逐字输入或分段填，不整段粘贴后秒提交。
4. **量按真人**：单次会话做完一件事就关，不挂机刷、不循环翻页；
   一天多次进站的，间隔拉开，像人想起来才看一眼。
5. **先看再动**：每步操作前截图确认页面状态，
   页面和预期对不上就停下汇报，不盲点。
6. **验证题出现就停**：人机验证弹出来，说明环境或节奏已被盯上；
   不要连刷重试，停下、截图、报主人，换时段或换节点再说。
   平台已明确限流/锁定/拒绝的，那个范围停手，不绕路硬撞。
7. **收尾留证**：操作完截图存档，报主人做了什么、结果在哪张图。

用 Playwright 写操作脚本时，把上面规矩写进代码：
`page.wait_for_timeout()` 带随机数、每步 `page.screenshot()`、
异常即停。输入用 `locator.press_sequentially(text, delay=随机毫秒)`
逐字打，不用 `fill()` 整段灌。启动上下文 import 本技能
`scripts/launch.py` 的 `open_headed_context()`，
不要手写 launch 参数——自动化标记、WebRTC 防泄漏、
档案权限都在里面，漏一个就多一处破绽。
不要用 stealth 插件去伪造指纹——
有头真窗口不需要伪造，伪造反而添破绽。

### 第 7 步：登录态保全

- 档案目录就是账号的「这台电脑」，备份它等于备份登录态。
  备份前先确认没有 Chromium 在用这个档案，再加密打包：

  ```bash
  tar -czf - -C ~/.agent-headed-browser/profiles <用途名> | \
    gpg -c --cipher-algo AES256 -o <用途名>-profile.tgz.gpg
  ```

  机器迁移时整目录解开搬走即可复活（跨系统 Cookie 加密
  限制见第 5 步）。
- 档案里有 Cookie，等同账号凭证：目录权限收紧（700），
  不进公开仓库、不发给任何人。POSIX 上收紧失败拒绝启动
  （有意的：档案不要放 FAT 等不支持 chmod 的文件系统）。
- 登录态过期（复开跳登录页）是正常现象，重走第 5 步即可，
  不要换档案、不要换出口国家。

## 故障排查

| 症状 | 查什么 |
|---|---|
| 启动报档案被占用/SingletonLock | 有别的 Chromium 还开着这个档案，先关；进程已死还报错，删档案里的 `SingletonLock` 文件 |
| 没有 DISPLAY 起不来 | 用 `xvfb-run -a` 包一层；没装 Xvfb 先装 |
| 页面打不开/超时 | 先 `curl -x` 验代理通不通；代理死了浏览器只会转圈 |
| 出口查出 hosting=true | 节点是机房 IP，换家宽节点，别拿它登录 |
| 验证题反复弹 | 停。查语言/时区/IP 国家是否对齐、节奏是否太快；换时段再试，不连刷 |
| 复开要重新登录 | 登录态过期或档案目录指错了；确认 --profile 路径没变，重登一次 |
| 截图空白 | 页面没加载完就截了；等 domcontentloaded 后再等 1–2 秒 |

## 边界

- 只操作主人自己的账号、主人授权的站点；
  不做批量注册、不做多账号轮换、不刷量。
- 重要账号（支付、主邮箱、资产类）不要走志愿者家宽节点：
  流量经过陌生人家的宽带，这类账号用主人自己的网络。
  家宽出口配的是侦察、比价、地区内容、一般账号操作。
- 密码与验证码不落盘；登录步优先主人亲手，代填口径见第 5 步。
