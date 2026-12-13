# 第二阶段行情档案

2026-12-13 UTC 固定原始响应。本目录包含独立项目第一阶段的两份已冻结输入副本，用来对账。采集、运算及输出均在本阶段项目内完成。未接触其他研究项目或账户。完整的 URL、原始文件字节数、保存时间、哈希与失败记录见 sources.csv。年度对照只提取了 2011–2025 年，产品页面所带样本截止日以后的最新内容只作为原始响应归档。

## 覆盖与口径

- 十列顺序为 TQQQ、QQQ、BIL、QLD、GLD、IEF、HYG、LQD、RSP、SPY。交易日期按照纽约交易所当地日期处理。各基金的缺口检查使用 SPY 的实际交易日期，并由两只真实杠杆基金的 NAV 日期交叉检查。QLD 自 2009-01-02 起、TQQQ 自 2010-02-11 起的 NAV 日期与市价日期完全吻合。HYG 共 4,505 行，与 SPY 日期完全一致。唯一空白是 TQQQ 首个市场交易日前的单元格，未填充任何价格。
- prices.csv 为美元复权收盘；prices_through_2025.csv 含首个阶段截至 2025-12-31 的 4,276 个市场日，prices_2026_reserved.csv 仅含此后截至 2026-11-30 的 229 个市场日。单独读取保留段时需要拼接 2025 年末的收盘才能计算首日收益。开发和准入仅应使用约定区间。2026 属回溯样本，严格按研究时点管理读取仍无法提供真正未来数据。
- open.csv 为 adjclose × open / close。对于持仓跨越除息日的隔夜持有人，这种调整开盘提供同口径的总回报近似。重建实际经纪商的未复权开盘、除息接收者、配息支付日和碎股再投资仍需逐份额处理。cash.csv 使用拆股调整收盘 C 与同源每股分配 D 的 (C[t]+D[t])/C[t−1] 累乘，锚定首日复权水平。已有拆股调整不能再乘拆股比例。现金在除息日按收盘价立即再投是一种研究假设。
- 开高低收、量、基金货币、代码、上市后完整性、正价格和正成交量全部通过。按数据商常见的 C[t]/(C[t−1]−D[t]) 再建每日回报，与复权列的最大绝对误差十只基金均 ≤0.023 基点。这验证同一数据商转换的一致性，漏分配须经其他来源识别。TQQQ、QQQ、BIL 与第一阶段冻结版本逐日报酬差最大均 <0.017 基点。现得价格可能回修，无法恢复历年真实时点的数据商版本。相同未来乘数不影响过去一段内的比例或齐次信号。

## 跨来源分配调查

用 Total Real Returns 名义分红再投年度表核验十只基金共 150 个完整年度；该网站并未证实其底层数据商独立性。五个年度绝对偏差超过 3 基点，详见 annual_checks.csv。为此建立额外的、更接近每股分配再投资的 corrected.csv，独立排查期间没有检查候选或 2026 策略表现。该情景在 cash.csv 上替换 QQQ 分配、2016 QLD 分配与 2012 HYG/LQD 分配，保持其他现金再投算法相同。

|异常|核验和保留的处理|
|---|---|
|QQQ 2011、2020|使用第一阶段冻结的 2009–2025 分配账本（独立 Nasdaq/Massive 出处及 SEC 核验见第一阶段 data/README.md），以及 Nasdaq 公布的 2026 除息事件，限定截至 11 月末。2011、2020 年更正情景与年度对照相差 0.22、−0.12 基点。|
|HYG、LQD 2012|Yahoo 两只 ETF 均漏列 11 月 1 日。Massive 列出 HYG 每股 0.510521 美元、LQD 0.378397 美元，支付日均为 11 月 7 日。以独立账本替换这一年度后，全年收益与参考值的绝对差均小于 1 基点。此误差可影响信用风险信号，即使策略不交易这两只 ETF。|
|QLD 2016|产品官网列出 3 月 23 日的分配 0.00530075 美元（按现有份额折算），Yahoo 未列；另外两项官方现金分配亦按发行方精度采用。Massive 财务数据同样列该日，但金额不同，发行方优先。市场更正口径收益 10.1701%，发行方 NAV 与发行方分配重建收益 10.0075%，Yahoo 复权价收益 10.0374%；年度第三方表列 12.14%。第三方差异的成因未获证明，保留原值与所有核对，不把无法解释的差额填补到每日序列。|

发行方折溢价与执行点差具有不同含义。全样本 QLD、TQQQ 的市价相对同日 NAV 的绝对差中位数分别约 3.47、6.83 基点，99 分位约 36.0、45.7 基点。未取得竞价深度、成交回报或真实券商摩擦。长期历史样本仅覆盖已存续基金，旧持仓构成、方法、交易制度和成本环境可能不同。

[Yahoo 历史价格接口示例](https://query2.finance.yahoo.com/v8/finance/chart/QLD?period1=1230768000&period2=1796083200&interval=1d&events=div%2Csplits%2CcapitalGains) · [年度参考示例](https://totalrealreturns.com/n/QLD?start=2010-02-11&end=2025-12-31) · [发行方 QLD 分配](https://www.proshares.com/api/distributionsummary/?fund=QLD&year=2016) · [发行方 QLD NAV](https://accounts.profunds.com/etfdata/ByFund/QLD-historical_nav.csv) · [Massive 分配说明](https://massive.com/docs/rest/stocks/corporate-actions/dividends)

## 重现

在本阶段项目根目录连续执行：

    python -B data/build_prices.py
    python -B data/check_data.py
    python -B data/correct_actions.py

无需外网或第一阶段目录。check_data.py 默认用 v1_prices.csv 来核对。sources.csv 的 saved_utc 会反映本机原始响应的文件保存时间，复制目录后的时间可能不同；以 sha256 检查内容。下载新版本时请单独创建目标目录，运行 python -B data/fetch_charts.py /tmp/新的行情目录。补充分配来源及精确 URL 和参数列于 sources.csv；Massive 原始响应是公开市场分配数据接口的 CSV。离线重现不要求使用该服务。未经修正和更正结果分别在 annual_checks.csv 与 annual_corrected.csv。逐笔差异见 distribution_delta.csv，内部因子、NAV 日历和第一阶段重叠检查分别见 action_checks.csv、nav_checks.csv、v1_overlap.csv。

采集次数低于预先约定的 60 次。沙箱内首个请求无法连接代理，一次获准的外网请求成功后顺序推进。Nasdaq 对三个非 Nasdaq 挂牌标的明确返回无记录；猜测的 QLD 发行方静态分配链接返回 404，随后从公开产品页找到实际 API。未使用无记录页面或 HTTP 错误页填充价格。
