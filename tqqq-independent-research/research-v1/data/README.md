# 行情、分配核对与重现

冻结主输入 `prices.csv` 的列为 Date, TQQQ, QQQ, BIL，单位为美元计价的复权水平。代码使用水平比值。首次可交易市价以来，TQQQ 的 3,997 个交易日均有报价；其上市前为空。QQQ 和 BIL 从 2009-01-02 至 2025-12-31 各有 4,276 行。共同日期完全一致，原始 OHLC、成交量、调整收盘无空行或重复日。TQQQ 每个观察日还能与 ProShares 的独立 NAV 日历对齐。没有为缺失的日期插值。原始响应也可能附带样本终点以后的最新元数据；主行情构建只提取区间内的时间戳、收盘和公司行动。

## 公开来源与时间关系

主价格来自 Yahoo Finance chart 每日价格快照，时间戳转美国东部交易日期；每个 HTTP URL、冻结文件、状态、实际字节数、sha256 与本地 UTC 保存时间见 access.csv。调整是事后统一缩放；估计的过去日收益、价格与过去均线的比例对未来统一倍数不敏感。交易发生日收盘和随后收益仍须按协议错位。数据商所作历史更正、回填和原始点差无法从单一快照恢复。没有使用基金费率去二次扣减真实基金收益。本数据包从公开市场资料构建，仅作本地研究；未购买任何服务。

[Yahoo Chart — TQQQ](https://query2.finance.yahoo.com/v8/finance/chart/TQQQ?period1=1230768000&period2=1767225600&interval=1d&events=div%2Csplits) · [QQQ](https://query2.finance.yahoo.com/v8/finance/chart/QQQ?period1=1230768000&period2=1767225600&interval=1d&events=div%2Csplits) · [BIL](https://query2.finance.yahoo.com/v8/finance/chart/BIL?period1=1230768000&period2=1767225600&interval=1d&events=div%2Csplits)

## 公司行动与外部核对

使用同源拆股调整的普通收盘 C 与每单位现金分配 D 逐日重建调整因子。Yahoo 的单日总回报倍数接近 C[t]/(C[t−1]−D[t])，各基金单日最大复算误差小于 0.013 基点。更贴近除息日收盘以现金买入碎股的倍数为 (C[t]+D[t])/C[t−1]。两种方法的 TQQQ 全期终值相对差约 0.083%，单日最大差 3.67 基点。实际现金到账和再投资可能延后到派息日。所有拆股已反映在收盘序列中。此核对能查出算法或时间错位，不能独立排除数据商漏记分红。

使用 Total Real Returns 的名义美元年度分红再投表检查 2011–25 的 45 项年度收益。主数据 TQQQ、QQQ、BIL 各自最大绝对差为 2.30、21.39、2.45 基点。舍入、分配和再投规则、底层数据商可能不同；该站的底层供应商独立性未确认。TQQQ 市价与 ProShares 官方每日 NAV 的绝对相对差，中位数 6.89 基点、99 分位数 45.72 基点，2020-03-18 最大达 191.25 基点。NAV 使用同一拆股基准，直接比较普通收盘。差距反映折溢价和估值时点，无法用于推算成交点差。

[Total Real Returns 年度表](https://totalrealreturns.com/n/TQQQ,QQQ,BIL?start=2010-02-11&end=2025-12-31) · [ProShares 每日 NAV 原表](https://accounts.profunds.com/etfdata/ByFund/TQQQ-historical_nav.csv)

QQQ 的 2020 日历年度在两份来源间差 21.39 基点，2011 年差 9.58 基点。核查用独立现金分配表构造 prices_sensitivity.csv，仅替换 QQQ 列。早年采用 Massive 的 QQQQ 和 QQQ 两代码的所有记录，覆盖 2009–2012。2013–2025 采用 Nasdaq 公布的 ex-date 与每单位现金，详见 qqq_reconciled_events.csv，日期全部落于有交易的日子。统一使用 (C[t]+D[t])/C[t−1]，使 2010、2011、2020 年 QQQ 名义收益分别改变 −23.49、−9.36、+21.26 基点。此核查在发现跨源差异以后才增加，不能用于重选策略。独立账本的量级与财报里的每股分配也一致。

| 异常 | 交叉证据 |
|---|---|
| 2010-06-25，Yahoo 再列 0.089 美元 | Massive 的 QQQQ 系列只在 06-18 记 0.08930 美元。独立分配表对截至 2010-09-30 的财年合计 0.32991 美元，基金经 SEC 申报的每股分配为 0.33 美元。 |
| 2011-12-27，Yahoo 另列 0.049 美元 | Massive 的 QQQ 记录只在 12-16 列当季分红。逐笔合计截至 2012-09-30 财年为 0.61667 美元，SEC 申报 0.62 美元。 |
| 2020-09-21，Yahoo 缺一笔 | Nasdaq 列每股 0.38824 美元，记录日 09-22、支付日 10-30。 |

[2010 财报 Financial Highlights](https://www.sec.gov/Archives/edgar/data/1067839/000110465910064790/a10-18275_1n30b2.htm) · [2012 财报 Financial Highlights](https://www.sec.gov/Archives/edgar/data/1067839/000110465913005075/a12-24340_1n30b2.htm) · [Nasdaq 分红](https://api.nasdaq.com/api/quote/QQQ/dividends?assetclass=etf&fromdate=2009-01-01&todate=2025-12-31&limit=600) · [Massive 分红记录接口](https://massive.com/docs/rest/stocks/corporate-actions/dividends)

## 实施量级和代表性

2018–2025 的日收盘价乘供应商成交量，中位数约为 TQQQ 35.09 亿美元、QQQ 141.39 亿美元、BIL 3.30 亿美元。同期最小值约为 3.01 亿、15.02 亿和 0.150 亿美元。该近似量仅反映全天，包括非收盘集合竞价。没有逐笔成交、竞价深度、申报截止时限的历史变化，以及按投资账户测得的买卖冲击或成交回报。即使订单很小，也无法由此证实每笔成交只需 5 个基点。TQQQ 真实历史最差交易日为 2020-03-16，收盘总回报 −34.47%；样本未包括互联网泡沫和 2008 危机期间的真实 TQQQ。初期基金规模与后期也有明显差异，不宜把数据完整误当作未来可交易性。

## 离线重算

项目根目录执行：

    python -B data/build_prices.py
    python -B data/build_sensitivity.py
    python -B data/audit.py

以冻结响应重新生成 CSV 不依赖网络。action_audit.csv 保存全部逐日重建，year_audit.csv 保存各年三资产的双方数值与误差，audit.json 保存覆盖、极值、成交量和 NAV 检查。access.csv 是抓取时收据；复制或解压后文件 mtime 可变化，不需要重建这张表。需要比对将来更新版本时，单独运行 python -B data/sources.py --download /tmp/新建目录；新的网络响应可能变动、出现限流或需要网络权限。Massive 的历史聚合行情超出现有服务权限，只使用其授权的免费连接所返回的公司行动响应；复现不需要该连接。raw 保存无效网页是为了留存失败尝试，不参与计算。没有使用题目授权范围外的资料。
