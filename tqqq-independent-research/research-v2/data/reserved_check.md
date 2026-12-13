# 锁定后保留段的独立行情复核

2026-12-13，在候选和选择过程锁定后读取。本次增加三次公共访问，五只基金共用一个 Total Real Returns 价格图页，另外两次从 ProShares 产品页所列分配 API 取得 TQQQ、QLD 的 2026 年官方分配。发行方每日 NAV 使用阶段二已冻结响应。访问均为 HTTP 200。本调查只检验资产回报，不改变策略选择、交易或晋级条件。

Jan 2 是 2026 年首个交易日。下表从该日收盘建仓计至 11 月 30 日收盘，不扣期末清仓费。初始单边费率 5 基点对应投入金额乘 1/1.0005，后续各次现金分配按复权口径再投。

|基金|起始及终止普通市价（美元）|Yahoo 市价总回报|另一个公开总回报序列|5bp 建仓后账户回报|发行方 NAV 加分配|
|---|---|---:|---:|---:|---:|
|TQQQ|52.35 → 50.37|−3.2145%|−3.2145%|−3.2628%|−2.8634%|
|QQQ|613.12 → 658.15|7.7100%|7.7101%|7.6562%|—|
|GLD|398.28 → 332.15|−16.6039%|−16.6039%|−16.6456%|—|
|QLD|70.10 → 73.35|4.7569%|4.7568%|4.7046%|4.8794%|
|BIL|91.42 → 91.67|3.2894%|3.2892%|3.2378%|—|

使用另一网页传给浏览器的五条名义美元分配再投财富序列，解码日历（UTC 日差）与 32 位浮点数，并核验标的顺序、终点及页面渲染的两位小数金额。五只基金和 Yahoo 的终点区间收益差均小于 0.024 基点，最大单日收益差小于 0.061 基点。不能确认该网页底层使用不同的交易所行情源。TQQQ、QLD 有独立发行方 NAV 与官方现金分配两项证据，市场回报分别比 NAV 回报低 35.11、12.24 基点，方向及量级一致。NAV/市价折溢价和估值时点差异仍存在，不能把 NAV 直接当作成交价。

作为另一种起点，把初始市值定在 2025-12-31 收盘，五只基金至 11 月 30 日的毛回报依次为 −3.8937%、7.5013%、−16.1893%、4.2957%、3.3346%。完整精度和两种起点的账本都在 reserved_check_results.csv。该段仅 229 个市场日，资产标价的一致性不会增加独立市场周期数。

[日总收益图及区间表](https://totalrealreturns.com/n/TQQQ,QQQ,GLD,QLD,BIL?start=2025-12-31&end=2026-11-30) · [TQQQ 官方分配](https://www.proshares.com/api/distributionsummary/?fund=TQQQ&year=2026) · [QLD 官方分配](https://www.proshares.com/api/distributionsummary/?fund=QLD&year=2026) · [TQQQ 官方 NAV](https://accounts.profunds.com/etfdata/ByFund/TQQQ-historical_nav.csv) · [QLD 官方 NAV](https://accounts.profunds.com/etfdata/ByFund/QLD-historical_nav.csv)

从本阶段项目根目录执行 `python -B data/reserved_check.py` 即可离线重建。直接输入为 data/raw 下五只基金原始图表与两份发行方 NAV、data/reserved_check_five.html 及两份 reserved_check_dist 文件。三份新增原始响应和复核产物的 SHA-256 收录于 reserved_check.sha256。
