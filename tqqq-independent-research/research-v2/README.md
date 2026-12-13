# 第二阶段 · TQQQ 的复利优势来自哪里？

[中文主报告](REPORT.md) · [历史全表](out/history/summary.csv) · [保留段累计回报](out/reserved/period.csv) · [交互研究图](explorer.html) · [实验总账](EXPERIMENTS.md)

研究覆盖 87 条静态与买持对照、93 条动态配置、9 个逐年选择程序和 16 项结果启发的挑战。交互图可下载后用浏览器打开，直接查看每个情景的有限前沿。主要检验未通过预设强证据条件。[历史判定](out/history/lock.json)

![锁定前的历史净值与回撤](out/history/fig_paths.png)

## 研究顺序

[第一阶段](../research-v1/README.md) 的历史为第二阶段已知信息。先锁定 [A 协议](PROTOCOL.md)，保存 [初次结果](prereg/summary.csv)，再登记 [B 探索](B_PROTOCOL.md) 和 [保留期观察名单](HOLD_LOCK.md)。第二阶段冻结提交为 `809a539ff800d6a8bab7f4fb77c3a967b85ca1dd`，日期为 2026-12-13 UTC。原实验中引用的提交属于独立本地研究仓库。此目录是公开快照，提供 [原冻结清单](FROZEN_SHA256SUMS)、代码、方法、汇总表和图形。

## 复跑

使用 Python 3.12、Bash 和 curl。请先在此目录的工作副本中安装依赖并核对来源。

```bash
python -m pip install -r requirements.txt
python fetch_inputs.py --list
```

可按各来源的使用权限取得数据，再执行主分析。完整重建和原始版本核证分别需要额外的公司行动数据与匹配的历史响应。逐日市场序列、逐日持仓与收益路径、原始网页和文献文件在本机生成或取得。文中引用这些文件时，以本地完整归档为准。[输入与重算步骤](INPUTS.md) · [行情版本](data/README.md) · [期权时点](options/README.md)

## 独立复核

- [学术与实践证据](lit/findings.md) · [上市前压力模拟](stress/REPORT.md)
- [账户方程](ledger.md) · [份额与执行复核](audit/README.md) · [保留段归因](audit/reserved_notes.md)
- [信息预测](information.md) · [风险匹配](matching.md) · [收益分解](attribution.md) · [统计推断](inference.md)
