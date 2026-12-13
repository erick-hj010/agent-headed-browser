# agent-headed-browser：有头浏览器＋家宽出口

**让你的智能体用真浏览器窗口、走住宅 IP 操作网站——
无头过不了的人机验证墙、机房 IP 过不了的风控墙，这套配齐了过。**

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
  指纹和家用电脑一致，不用 stealth 插件伪造；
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
  --proxy socks5://127.0.0.1:1080 --locale ja-JP --timezone Asia/Tokyo \
  --check-ip --screenshot check.png
```

输出里 `hosting=false`、国家对、语言时区对齐，就可以拿这个档案登录了。
完整落地步骤、真人节奏规矩、故障排查表都在 [SKILL.md](SKILL.md)，
那是写给智能体照着执行的。

## 边界

只操作自己的账号；不做批量注册、多账号轮换、刷量。
重要账号（支付、主邮箱、资产类）不要走志愿者家宽节点，
用自己的网络。密码不经过智能体、不落盘。

MIT 许可。
