# 第二阶段的公开证据如何约束策略设计

产品有每日复位机制，管理波动有经济理由；文献对能否提高可交易账户的复利存在分歧。以下证据用来提出可失败的假设、选择对照和识别时间错误。未把任何论文收益、供应商策略业绩或未来观测接入策略。访问日期为 2026-12-13 UTC。

## 压低风险和赚取超额回报是两个命题

Moreira 与 Muir 在股票市场、多个股票因子和外汇套息中发现，历史高波动期减仓能提高其样本的 Sharpe 比率与均值—方差效用；条件预期收益未随方差同比增长。研究对象、融资和标准化方式均与持有 TQQQ 的小额无融资账户不同。Cederburg 等人直接检验了 103 个股票策略，发现张成回归的 alpha 可以显著，同时现实中只用已知信息构造的组合，Sharpe 和确定性等价回报却常低于原策略，主要问题是关系随时间改变。Bongaerts 等人在多个股市发现，常规风险缩放可能扩大回撤，只在波动率极端时调整在其样本中有较好结果。因此应同时考核风险相近的静态杠杆、单独波动控制及带附加门控的完整账户。研究者可以先证明波动可预测，再独立检验净复利与尾部损失。[Moreira 与 Muir](https://doi.org/10.1111/jofi.12513) · [Cederburg 等人](https://ideas.repec.org/a/eee/jfinec/v138y2020i1p95-117.html) · [Bongaerts 等人](https://ideas.repec.org/a/taf/ufajxx/v76y2020i4p54-71.html)

S&P 的公开方法给出了已实施的价格指数规则。风险暴露为 min(杠杆上限, 目标波动率／滞后实现波动率)，并区分融资、现金与标的回报。参数表列 S&P 500 Daily Risk Control 10% 的总回报版本为 150% 上限、日频调整、2 日观察时滞、双速度参数 94%／97%、2009-05-13 推出。这说明风险预算、杠杆上限和信号时点可以明确定义。指数自身不能按发布点位成交，其路径也没有证明 TQQQ 上同样的实施效果。项目据此使用可持有的实际基金和显式摩擦，无须复制商业指数的参数。[指数数学方法第 39 页起](https://www.spglobal.com/spdji/en/documents/methodologies/methodology-index-math.pdf) · [参数表](https://www.spglobal.com/spdji/en/documents/additional-material/sp-risk-control-indices-parameters.pdf)

## 期权信号值钱的对象是什么

Cboe 的 VXN 来自 NDX 与 NDXP 期权，目标期限 30 天，数值以年化波动率百分点报价。广基波动指数方法表明，常规交易时段包括美东 9:31 至 16:15，每 15 秒播报；VXN 首个指数值日期为 1995 年 1 月，实际推出在 2001 年 1 月。历史收盘档的发布日期无法逐条验证。使用前期已知值并处理缺失至关重要，尤其不能把含 16:00 后信息的结果用于 ETF 当日 16:00 成交。[Cboe VXN](https://www.cboe.com/us/indices/dashboard/vxn/) · [方法与时间表](https://cdn.cboe.com/resources/indices/governance/Volatility_Index_Methodology_Selected_Broad_Based_Index_Equity_and_ETF_Volatility_Indices.pdf)

Bollerslev、Tauchen 与 Zhou (2009) 研究美国整体股市的隐含方差和**高频**实现方差之差，发现高方差溢价能正向预测其样本的中期市场回报，最明显于季度尺度。Johnson (2017) 发现 VIX 期限结构斜率包含方差风险价格信息，预测标的是方差互换、VIX 期货与跨式期权的超额回报。两项研究都给“恐慌就减仓”提出反例。VXN 是风险中性定价所隐含的指数波动尺度，可能改善近期实现波动估计；价格保险需求亦会抬升其值。VIX 与 VIX3M 比较使用标普期权，只是跨资产状态代理。应分别检验未来 1、5、21 日波动和方向收益，再比较加入 VXN 或期限结构后账户相对纯历史波动控制的结果。[Bollerslev 等人论文 PDF](https://public.econ.duke.edu/~boller/Published_Papers/rfs_09.pdf) · [Johnson](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2548050)

## 趋势、均值回复与跨市场代理

Moskowitz、Ooi 与 Pedersen (2012) 在 58 个流动期货及远期上报告时间序列动量，作者公开了 1985-01 至 2009-12 的月度多空因子，用过去 12 个月方向、1 个月持有。原工作簿 trend-workbook.raw 含月度因子与披露两张表，可用电子表格程序按 XLSX 格式打开。它是成品因子数据，并未提供逐合约生产代码。Kim、Tse 与 Wald 在重检中发现，去除波动缩放后其样本的时间序列动量与买持差距小且 alpha 差不显著。项目用同频率、同波动预算的门控消融检验趋势的增量；单一科技权重较高的股票基金与多市场期货多空组合有重大差异。[作者研究页](https://www.aqr.com/Insights/Research/Journal-Article/Time-Series-Momentum) · [作者原始数据说明](https://www.aqr.com/Insights/Datasets/Time-Series-Momentum-Original-Paper-Data) · [Kim 等人](https://ideas.repec.org/a/eee/finmar/v30y2016icp103-124.html)

Nagel (2012) 将股票市场短期反转策略收益用作流动性供给代理，危机中流动性提供者的条件回报更高。个股间提供流动性与一只指数 ETF 的五日反转交易不同，此机制只支持把短反转和短延续作互相可证伪的对照。Gilchrist 与 Zakrajšek (2012) 通过公司层面的债券数据分离违约成分与超额债券溢价，后者变化与经济和资产价格有关。HYG/LQD ETF 比率还包含久期、息票和成分差异，无法复制这种净化。RSP/SPY 反映等权与市值权重的相对表现，还携带行业与规模风格暴露。信用或宽度信号若只改善组合风险而没有区分随后方向，不足以证明可预测纳指收益。[Nagel](https://doi.org/10.1093/rfs/hhs066) · [Gilchrist 与 Zakrajšek](https://doi.org/10.1257/aer.102.4.1692)

## 资产配置、几何增长与下行保护

Avellaneda 与 Zhang 的研究把杠杆 ETF 与其标的的长期收益差联系到实际方差和杠杆成本。忽略费用和跟踪偏差时，小幅日收益 r 对应 log(1+Lr)−L·log(1+r)≈−L(L−1)r²/2。L=3 时代价约为每日 −3r²；日变动大时该展开误差会急增。这个等式给出了提前减仓可能有用的条件，也说明在持续上涨、波动较低的时期，少持杠杆有真实机会成本。[Avellaneda 与 Zhang](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1404708)

对定期恢复到固定非负权重的组合，忽略成本，若期间资产总回报乘数 gᵢ>0，则 log(Σwᵢgᵢ)≥Σwᵢlog(gᵢ)。复利相较**各成分按权重计算的对数收益**有分散化贡献。以此公式不能推出其超过表现最好的资产、自然漂移的买持组合或同等风险的廉价两资产组合。Willenbrock (2011) 展示固定权重再平衡与买持权重自然提高赢家占比的区别。Baur 与 Lucey (2010) 在美国、英国和德国样本发现黄金在极端股票市场条件有一定避险能力，但组合分析中的避险效应短暂。IEF 承担久期风险，金价与股价的相关性也会改变。将买入 IEF/GLD 的静态备选和动态备选一起比较，可以检查所谓择时增益是否主要来自分配给不同资产。[Willenbrock 全文](https://arxiv.org/pdf/1109.1256) · [Baur 与 Lucey](https://doi.org/10.1111/j.1540-6288.2010.00244.x)

Black 与 Perold 提出的 CPPI 将风险敞口设为组合现值高于保护底线的缓冲金额乘以倍数。Cont 与 Tankov 显示，连续扩散、持续交易条件下的保护，在存在跳空时会出现可观的穿底概率，风险随倍数提高。用 QQQ 距过去高点的回撤切换 TQQQ 权重只是一种相关形状的状态规则，其参考点是标的净值，很可能与账户高水位不同。隔夜跳跌可以先于减仓；退出后急反弹又可能拖延恢复。应直接检查实际最大回撤、尾部损失及从低点恢复的时间，避免把回撤阈值当作保证。[Black 与 Perold](https://doi.org/10.1016/0165-1889%2892%2990043-E) · [Cont 与 Tankov](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1021084)

## 选择偏差与可复核实现

Harvey、Liu 与 Zhu 将大规模因子筛选视为多重检验问题。Bailey 与 López de Prado 的 deflated Sharpe ratio 进一步考虑试验数量和非正态分布。两篇研究的阈值不能直接移用于相关性很强、按约束选取对数增长率的 ETF 规则。可移用的原则是保存所有失败，评价完整选择程序，用同日期配对收益和执行成本作比较，按主要目标限制比较次数。历史复用、样本短、信号互相依赖导致的误差仍会存在。公开 R 包 PerformanceAnalytics 的 Return.portfolio 源码与注释将再平衡权重解释为期末权重，在该根价格条收盘后开始生效。可据此复核交易日先计算旧仓收益、收盘再交易的时间约定；交易成本和实际资金约束需要独立记账。[Harvey 等人](https://doi.org/10.1093/rfs/hhv059) · [Bailey 与 López de Prado](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551) · [Return.portfolio 源码](https://rdrr.io/cran/PerformanceAnalytics/src/R/Return.portfolio.R)

## 检索过程、版本与限制

共 50 次 HTTP 请求，包含一次普通沙箱代理连接失败和一次允许的外层重试。逐项 URL、重定向后 URL、UTC、HTTP 状态、返回字节和 SHA-256 见 downloads.tsv。curl 只有在远端实际返回内容时才有档案；部分 403、404、410、429 或网络失败，响应若存在亦保留。无法读原期刊付费正文时，仅使用作者摘要及经 DOI 核对的书目。NBER 的若干页面返回 403，转用作者 SSRN、OpenAlex、IDEAS 或作者学校 PDF。第一次 S&P 方法链接及第一篇 CPPI 跳空论文链接失效，后取得有效版本。cond-vol.raw 对应不相干条目，已根据题名排除；Conditional Volatility Targeting 采用 cond-pub.raw。VIX 单独方法文档仅作辅助，VXN 时刻与标的以专门的广基方法文档为准。历史时段的网页修订与交易所每条指数实时公布情况并未完整留档。

本目录的 HTML、PDF、JSON、XLSX 快照及下载脚本只服务研究核查。PDF 的布局文本由 pdftotext -layout 生成。运行 python verify.py 可离线核验收到的原始内容。若重新联机获取，先把 collect.py 及 round2.py 至 round5.py 复制到空目录，在副本运行；动态网页、API 与商业方法文档可能已更新。研究回测不依赖任何联机重抓或原作者代码运行。
