# XHS 登录误判修复

## Todo

- [x] 审查 XHS 登录检测、CDP 启动和登录回退链路
- [x] 修复 `XiaoHongShuClient.pong()` 对已登录状态的误判
- [x] 修复 `XiaoHongShuLogin.login_by_qrcode()` 在已登录场景下错误等待二维码的问题
- [x] 修复 `XiaoHongShuCrawler.start()` 的预登录判断顺序
- [x] 为已登录误判路径补充自动化测试
- [x] 运行针对性测试并记录结果

## Review

- 已验证 `uv run pytest tests/test_xhs_login_state.py -q`，6 个用例全部通过。
- 已验证 `uv run python -m compileall media_platform/xhs tests/test_xhs_login_state.py` 可通过。
- 本次修复未调整 CDP 与标准模式的 profile 目录策略，只修复了“已登录被误判为未登录”的检测与回退路径。

# CDP 接管现有浏览器

## Todo

- [x] 审查现有 CDP 启动与连接逻辑
- [x] 实现“优先连接现有 CDP 浏览器，否则拉起新浏览器”
- [x] 修复外部浏览器 attach 模式下的 cleanup 语义
- [x] 补充 attach-first 单元测试
- [x] 运行针对性测试并记录结果

## Review

- 已验证 `.venv/bin/pytest tests/test_cdp_browser.py -q`，5 个用例全部通过。
- 已验证 `.venv/bin/python -m compileall tools/cdp_browser.py tests/test_cdp_browser.py` 可通过。
- attach 模式下不再关闭或杀掉外部浏览器进程；仅回收当前管理器持有的连接引用。
- 当 `CDP_DEBUG_PORT` 上没有可接管的浏览器，仍会回退到原有的自启动浏览器流程。
