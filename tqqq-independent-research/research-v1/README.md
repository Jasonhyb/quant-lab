# TQQQ 的月度波动调仓能否提高长期净复利？

**11 个候选均未通过预设晋级条件。** 开发期选出的规则在 2018–2025 年留出期取得 29.17% 净 CAGR、51.05% 最大回撤；开发期锁定的静态 TQQQ/BIL 组合分别为 30.95%、76.08%。调仓降低了回撤，仍突破研究预设的 45% 回撤预算。

[中文主报告](REPORT.md) · [事前研究协议](PROTOCOL.md) · [完整比较](results/summary.csv) · [逐项判定](results/verdict.json) · [全部试验](EXPERIMENTS.md)

![留出期净值和回撤](results/holdout.png)

## 复现

公开版提供研究代码、图表、汇总结果、数据获取路径与原始冻结版的文件哈希。冻结时间与原始提交分别为 2026-12-11 08:55:27 UTC 和 `d956f6001fef04d37176ce0552a05de5f1099551`。供应商原始日线与分红档案由读者按其数据使用权限自行获取。来源的历史响应和实时下载可能不同。[来源与访问记录](data/access.csv) · [原冻结版哈希清单](FROZEN_SHA256SUMS)

使用 Python 3.12、curl 和 Bash。在项目根目录执行以下命令即可重建主研究。下载脚本跳过已存在的输入。

```bash
python -m pip install -r requirements.txt
python data/fetch_public_inputs.py
python data/build_prices.py
python test_engine.py
python study.py
python diagnostics.py
python verdict.py
```

基础行情由 `data/raw/query2_TQQQ.json`、`query2_QQQ.json`、`query2_BIL.json` 三个 Yahoo Chart 响应生成。若下载受限，可按 access.csv 中的 URL 自行获取并使用同名文件。仅重建主策略时，也可准备等价的 `data/prices.csv`，列为 Date,TQQQ,QQQ,BIL，值为美元调整收盘价，再从 test_engine.py 开始运行。

完整复跑还需要旧代码 QQQQ 与新代码 QQQ 的 Massive 公司行动数据。按 access.csv 中两条 stocks/v1/dividends 路径和参数，用可访问相应数据的连接取得响应。将结果记录导出为带表头的 CSV，分别保存为 `data/raw/massive_qqq_2009_2012.csv` 和 `data/raw/massive_qqqq_2009_2011.csv`；计算所需字段为 ex_dividend_date 和 split_adjusted_cash_amount。再运行以下命令，重建替代行情、独立账本、执行压力情景及图表。

```bash
bash reproduce.sh
```

可用 `sha256sum data/prices.csv data/prices_sensitivity.csv` 对照 FROZEN_SHA256SUMS 的对应行。机器、字体和随后修订的数据都可能改变文件哈希。研究代码、成本模型及检验结果另见 [账本与时序审计](audit/README.md)、[数据局限](data/README.md) 和 [产品及执行资料](sources/README.md)。
