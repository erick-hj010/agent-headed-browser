# 升级日志

## v0.2.3 — 2026-12-14（第三轮审查修复）

- **`--check-ip` 不再误报通过**：响应 `status=success` 但缺 `hosting` 字段或该字段非布尔值时，判自检失败返回 1（原先仍退出 0）；`hosting=true` 仍按机房出口失败返回 1。
- **档案权限失败测试收紧**：helper 例改 `assertRaises` + `assert_not_called` 锁「chmod 失败必须中止、不启动浏览器」，CLI 例明确断言退出码 2 与报错文案（原断言存在假绿）。
- **测试**：新增缺 `hosting` / 非布尔 `hosting`（整数 0、字符串）回归用例，`tests/` 共 79 项离线用例全绿。

## v0.2.2 — 2026-12-14（第二轮审查残留）

- **「去掉自动化标记」口径收紧**：三语 README 与 SKILL.md 写明只是关掉 Chromium 自带自动化开关（`navigator.webdriver` 不为 true），不等于站点识别不出自动化、不保证过风控；启动参数断言补进测试。真实 Chromium/代理集成仍未测（离线 mock）。

## v0.2.1 — 2026-12-14（审查修复 + 健壮性 + 测试补齐）

- **代理账密不再进日志**：自检输出只显示协议/主机/端口（原先 `--proxy http://user:pass@host` 会把密码原样打到 stdout）。
- **档案权限收紧失败不再静默**：POSIX 上 chmod 700 失败直接中止并说明路径（CLI 返回 2、helper 抛 PermissionError）；CLI 与 `open_headed_context()` 共用 `prepare_profile()`。
- **截图失败返回非零码**（原先只打印、退出码仍为 0）；`--hold` 负数直接报错（原先静默跳过保持）。
- **出口 IP 页清理**：查询页创建失败走受控失败返回 1（原先异常外抛）；关闭查询页失败只提示、不覆盖原退出码。
- **代理解析边界**：SOCKS5 仅密码（无用户名）同样拒绝；显式端口 0 报错，不再悄悄替换成默认端口。
- **健壮性**：新增 `--launch-timeout`（默认 30000ms）/`--navigation-timeout`（默认 60000ms）；同 profile 进程互斥锁（flock，Windows 降级提示放行）；启动错误分类提示（档案占用/可执行文件缺失/超时/调试端口冲突）。
- **测试**：`tests/` 76 项离线用例（原 7 项预期失败全部转正；负 hold、截图失败、目录错误三处旧行为断言随新契约更新）。
- **英日 README**：新增 README.en.md / README.ja.md，三版互加语言链接。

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
