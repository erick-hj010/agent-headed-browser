# 测试

纯标准库离线测试（Python 3.11+），Playwright 全程 mock，不开真浏览器、不联网：

```bash
python3 -B -m unittest discover -s tests -v
python3 -B tests/audit.py   # 行命中审计（辅助，非门禁）
```

覆盖代理解析、启动参数、档案权限与互斥锁、CLI 生命周期、
出口 IP 自检与清理路径。真实 Chromium/代理集成未在此覆盖。
