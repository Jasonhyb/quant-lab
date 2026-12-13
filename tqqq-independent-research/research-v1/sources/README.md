# 公开证据与历史检查点

本目录只作产品机制、数据口径与执行条件核验。时间戳为 UTC，原始内容的 URL、抓取时间、字节数及 SHA-256 见 [archive.tsv](archive.tsv)。2026 年版网页和说明书含样本结束后的信息，只用来解释产品和复核过去数据。策略信号从未使用其中的价格、报价、业绩、持仓或费率。

## 为什么 TQQQ 的路径重要

TQQQ 自 2010-02-09 成立，目标为扣费前纳斯达克 100 指数**单日**涨幅的三倍。基金使用衍生品并每日调仓。指数日内一度接近跌去三分之一，招募说明书提示投资可能全损，即使指数随后反弹。基金面临跟踪、流动性、互换对手方和期货基差风险。ETF 成交于二级市场，收盘市价与基金 NAV 可有折溢价。用基金实际含息价格计算历史收益时，基金费率和衍生品融资影响已经反映在价格中。[ProShares 产品页](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq) · [2026-09-28 简明招募说明书，第 3–6 页](https://www.proshares.com/globalassets/proshares/prospectuses/tqqq_summary_prospectus.pdf)

若忽略融资、分红与费用，对指数每日简单收益 r 和理想倍数 L，有 log(1+Lr) − L log(1+r) ≈ −L(L−1)r²/2。L=3 时，相对三倍指数对数回报的二阶差约为 −3r²。只有在日变动较小且标的与杠杆资产仍有正净值时该近似才适用。按日累加可知同一终点下，高实现方差损害杠杆复利。市场上行足以抵消费用和波动损耗时，高杠杆仍可大幅跑赢。此关系本身不能预测何时减仓有利。Avellaneda 与 Zhang 的 2009 年工作在实际杠杆基金上检验了杠杆回报和实现方差的关系。FINRA 同年给出波动与持有期风险的反例。[论文摘要及 DOI](https://doi.org/10.2139/ssrn.1404708) · [FINRA Regulatory Notice 09-31](https://www.finra.org/rules-guidance/notices/09-31)

QQQ 跟踪 Nasdaq-100，由纳斯达克上市的大型非金融企业构成。以 QQQ 的市场回报代理可交易风险暴露，会同时包含基金费用、分红及交易价格相对净值的微小差异。BIL 投资剩余期限约一到三个月的美国国库券，并产生分配和费用，现金袖套价值可以波动。BIL 在 2007-05-25 成立。[Invesco QQQ](https://www.invesco.com/qqq-etf/en/about.html) · [State Street BIL 资料](https://www.ssga.com/library-content/products/factsheets/etfs/us/factsheet-us-en-bil.pdf)

## 两个日历年核验

| 年份 | ProShares TQQQ 基金年度回报 | 第三方 TQQQ 市价含息 | QQQ 市价含息 | BIL 市价含息 |
|---|---:|---:|---:|---:|
| 2022 | −79.03% | −79.09% | −32.58% | +1.38% |
| 2023 | +198.19% | +198.05% | +54.86% | +4.94% |

基金数据取招募说明书第 7 页年度柱图。第三方年度数取当年最后交易日相对上一年最后交易日的变动，页面明确标注再投资分红和关闭通胀调整。二者分别提供 NAV 与市价口径的量级检查。无法断言第三方和主要行情商的上游来源完全独立。全期数据核对见项目 data/。发行人日 NAV 文件的 NAV 变化会受除息影响。分红汇总另有每股分配及除息、派发日，发行人提示历史分红未随之后拆股同步调整。重建总回报需要让 NAV 与每股分红采用同一拆股尺度。[招募说明书](https://www.proshares.com/globalassets/proshares/prospectuses/tqqq_summary_prospectus.pdf) · [市场价格年度回报](https://totalrealreturns.com/n/TQQQ,QQQ,BIL) · [ProShares 历史 NAV](https://accounts.profunds.com/etfdata/ByFund/TQQQ-historical_nav.csv)

## 从历史收盘价走向可成交订单

发行人标注截至 2026-12-10 的 30 日买卖报价中位全价差为 TQQQ 0.02%，BIL 0.01%。这是样本结束后的横截面参考，并不能证明 2011–2025 年的实际成交成本。BIL 的定义为每十秒 NBBO 观察值相对中点的全价差，再取 30 个日历日中位数。收盘竞价的冲击、交易所或券商收费、报价中点偏离和半日市须另核实。[ProShares](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq) · [State Street](https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-bloomberg-1-3-month-t-bill-etf-bil)

纳斯达克接受 MOC/LOC 收盘竞价委托并于通常交易日 16:00 ET 交叉撮合。NYSE Arca 同样有闭市竞价及其冻结窗口。次日收盘成交假设允许前一日信号有足够提交时间，但实际委托须提前确定股数，竞价前无法精确知道账户闭市价值或成交价。有些券商不支持竞价碎股或在交易所截止前停止受理。真实成交需观察使用具体券商、账户规模、订单类型时的目标权重误差、成交率以及两只 ETF 同时切换的资金可用额；历史收盘数据对这些问题没有直接观测。[Nasdaq Open/Close](https://www.nasdaqtrader.com/Trader.aspx?id=OpenClose) · [NYSE 交易与竞价时间](https://www.nyse.com/trade/trading-information)

## 抓取与失败记录

首次在普通沙箱试取 endpoints.tsv 前八项，代理连接失败且无返回内容。随后使用环境准许的公开只读 HTTP 下载，同批和后续请求均返回 200。BIL 旧地址跳转到有 state-street 前缀的现页。investor.gov 猜测的路径跳转为与本研究无关的订阅费公告，已排除，原始回应以 sec.raw 留档。FINRA 的 09-31 通告有明确的杠杆基金风险说明。初次从 TQQQ fact sheet 的 PDF 提取文本丢失大部分字体，改为 OCR 页面辅助阅读。tqqq_fact.txt 有识别误差，数值及历史柱图以可直接提取文本的 summary.pdf 为准。summary.txt、bil_fact.txt 是 pdftotext 的布局文本。所有公开请求均未使用用户账户。

归档为离线复核的确定版本。若需重抓可按 endpoints.tsv 各 URL 单独执行 curl -fLsS，务必输出到新目录。发行人文件会滚动更新，返回相同 URL 也可能不同于归档。
