# 期权隐含波动率输入

2026-12-13 UTC 抓取。以 Cboe 各指数未调整的 CLOSE 为唯一数值来源，在 2009-01-01 至 2026-11-30 窗口取日期并集。纯信号、无可交易的指数回报。原档可能有窗口外日期；脚本先截断再做一切核对和输出。CSV 的行日历是指数日历，并非 ETF 可交易日历。必须先按 ETF 实际日期对齐，再施加协议指定的滞后。所有缺失保持空白，未用第三方价格补齐。读取权限仅限本地研究。

|指數|标的和目标到期|首个官方档观察值|可验证的正式启动|使用限制|
|---|---|---|---|---|
|VIX|SPX 期权的 30 天预期波动，百分数年率|2009-01-02（窗口内）|现代方法 2003-09-22|是大盘而非纳指的隐含风险|
|VXN|NDX/NDXP 期权的 30 天预期波动，百分数年率|2009-09-14|2001-01|直接相关，但隐含波动含方差风险溢价、报价和插值影响|
|VIX3M|SPX 期权的 93 天预期波动，百分数年率|2009-09-18|现方法文件列 2013-10|早于正式发布的回填值不可视为当时可观察。保守采用截止2013-10-31全部屏蔽，2013-11-01起可作先验信号|

Cboe 网站直接提供各指数名下官方序列，方法和指数说明快照在 raw/。VXN 方法为 v10.0，最近修订日 2026-12-07；VIX 方法为 v6.0、2026-02-26；VIX3M 方法为 v7.0、2026-03-04。VXN 文件第7节、VIX 第5节及 VIX3M 第7节给出起始描述。VIX3M 的旧标识 VXV 是否在 2013 年前提供完全一致且当时公开的数值，本次未建立连续发布档案。禁止凭今天的历史列替代此前的可用性证据。VXN 的当前说明日期在评价截止之后；引用它是核对名称、机制和档案的辅助证据，无法证明此版本规则曾支配所有旧数据。

现代常规时段三者大致每 15 秒计算至美东 16:15，节假日或提前收市可能不同。因此同一日期的最终值不能驱动当日 16:00 ETF 收盘单。日历史文件只有交易日期，没有发布服务器或接收端首次可见时间；下一交易日交易仍依赖前一日数据及时到达。无法证明每个历史值在次日交易前的准确版本，当前文件可能吸收事后修订或方法变更。实盘需核验订阅授权、到达时刻、数据质量和缺失时的统一处理。本次未购买服务，未执行交易。

## 数据核验与重建

在本目录运行 `sha256sum -c raw.sha256`，然后 `python build.py`。需 Python 和 pandas，无网络请求。options.csv 的 SHA-256 为 `f700b74af5b08b733883828ade447cb31688629e83825fba04672da20d1318a1`。程序检查官方历史日期唯一、排序和正收盘，核验 OHLC 自洽并保留分项计数。3 列并集 4541 行，缺失 VXN 209、VIX 2、VIX3M 215；参见 missing_on_union.csv。绝大部分缺失在初始档案覆盖前或美股休市日，不能据此增加 ETF 交易日。2021-04-02 和 2021-12-24 是独有 VXN 的例子。

Yahoo Finance 的指数历史 JSON 仅供第二渠道校勘。按元数据交易所时区将 Unix 时间戳转日期，忽略 Yahoo 空值。重合日内绝对差不大于0.01个波动率点（允许浮点误差）的数量为 VXN 4314/4330、VIX 4496/4508、VIX3M 4317/4326。最大差分别为3.49、2.61、1.05点。checks.csv 和 discrepancies.csv 保留计数与全部超限日期。官方数据保留原值，未用 Yahoo 替换。第二渠道亦可能使用 Cboe 数据；交叉核对可查出部分转录、日期和收盘版本差异，不能独立重建期权报价或确认发布时点。

## 访问记录（合计 25 次）

所有实际尝试如下，每个花括号中的代码各对应一次 GET。raw.sha256 覆盖全部成功响应。文件名保持可与URL一一对应。HTTP 失败时未作为数据。时点为 2026-12-13 UTC。

|尝试|公开来源/资源|结果|
|---|---|---|
|1–3|https://cdn.cboe.com/api/global/us_indices/daily_prices/{VXN,VIX,VIX3M}_History.csv|沙箱代理连接失败，curl 7|
|4–6|同上|批准联网后全部 200，raw/ 下原名|
|7–9|https://fred.stlouisfed.org/graph/fredgraph.csv?id={VXNCLS,VIXCLS,VXVCLS}|全部503|
|10|https://www.cboe.com/tradable_products/vix/vix_historical_data/|200，historical.html|
|11–13|https://fred.stlouisfed.org/data/{VXNCLS,VIXCLS,VXVCLS}.txt|全部503|
|14|https://cdn.cboe.com/api/global/us_indices/governance/VIX_Methodology.pdf|200，vixmethodology.pdf|
|15|https://cdn.cboe.com/api/global/us_indices/governance/Volatility_Index_Methodology_Cboe_Volatility_Index.pdf|200，volatility-index-methodology.pdf；两方法文档逐字节相同|
|16–18|https://query2.finance.yahoo.com/v8/finance/chart/%5E{VXN,VIX,VIX3M}?period1=1230768000&period2=1796083200&interval=1d|全部429，无有效载荷|
|19–20|https://www.cboe.com/us/indices/dashboard/{VXN,VIX3M}/|200，dash_代码.html，各自链接方法和价格源|
|21|https://cdn.cboe.com/resources/indices/governance/Volatility_Index_Methodology_Selected_Broad_Based_Index_Equity_and_ETF_Volatility_Indices.pdf|200，vxnmethod.pdf|
|22|https://cdn.cboe.com/resources/indices/governance/Volatility_Index_Methodology_Selected_SPX_Target_Expected_Volatility_Term_Indices.pdf|200，vix3mmethod.pdf|
|23–25|https://query1.finance.yahoo.com/v8/finance/chart/%5E{VXN,VIX,VIX3M}?period1=1230768000&period2=1796083200&interval=1d|全部200，User-Agent Mozilla/5.0，yahoo_代码.json|

Cboe 页面展示的分发主机也包含 cdn-api.cboe.com；本次抓取使用 cdn.cboe.com。三个纯文本方法文件由原 PDF 运行 pdftotext -layout 生成，仅供本地定位引用。
