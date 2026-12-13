# 升级日志

## v0.2.0 — 2026-12-13

- 按 Gemini 评审修改（必须改 7 条）：--hold 关窗不再崩溃、
  代理 URL 解析重写（socks5h 归并、带账密 SOCKS 拦截并给改法）、
  --check-ip 校验状态且失败返非零码、无显示器服务器人工登录三条路、
  系统依赖/字体与 mihomo ≥1.19.34 最小配置、密码代填口径统一、
  README 收敛绝对化表述并加对比表。
- 建议改采纳：可 import 的 open_headed_context()、档案 700 权限、
  no_viewport、WebRTC 防泄漏、自检扩 languages/窗口尺寸、
  代理解析单测。

## v0.1.0 — 2026-12-13

- 首版：有头 Chromium＋持久化档案＋本地 SOCKS/HTTP 代理出口，
  语言/时区与出口地区对齐，出口 IP 自检（hosting 判定），
  真人节奏操作规矩与保号边界，故障排查表。
- `scripts/launch.py`：参数化启动器（档案/代理/语言/时区/截图/自检/保持窗口）。
- 与家宽技能 vpngate-auto-sub 配套：家宽供住宅出口，本技能管浏览器。
