# 取得输入并复跑第二阶段

以下命令从仓库里的 `research-v2/` 运行。第一阶段公开项目在同级 `../research-v1/`。在单独的工作副本中复跑，生成结果会写入 `out/`。第三方提供方可能限流、调整访问授权，或在相同 URL 下更新历史值。

## 最小主研究

需要 Python 3.12、curl 及研究依赖。13 个输入足以运行两段历史回放：十只 ETF 的行情响应（含收盘、开盘、分配、拆股）和 Cboe 的三份官方指数历史。脚本只使用窗口内 CLOSE，保留日期并集和缺失。指数只参与信号计算。

```bash
python fetch_inputs.py --list
python fetch_inputs.py
python tests_ledger.py
python run.py --extra
python run.py --extra --reserved
python inference.py
```

`--list` 离线列出每个来源及应存放的相对路径。有权自行取得数据的读者，也可以先将响应放在相应位置，执行 `python fetch_inputs.py --prepare-only`。默认流程生成 prices、open、cash 及 options 面板，运行成本、收盘延迟、开盘和现金分配情景。已有 `data/corrected.csv` 时，运行器还会加入独立校正分配情景。第二阶段复放至 **2026-11-30**，封存期是已经发生的历史，未来表现仍未知。历史头寸、时间序列和逐笔输出在本机重建。[ETF 来源及原始版本](data/sources.csv) · [期权数据来源](options/README.md)

## 完整复算与档案核验

`python fetch_inputs.py --audit-inputs --list` 列出可直接取得的附加来源，包括十个年度核对页面、两份发行方 NAV、分配来源、三个 Yahoo 指数序列、五基金保留期核对页及两份 2026 分配记录。去掉 `--list` 才发出请求。已有非空文件会保留。若提供方返回 HTML 验证页，删除该响应并自行取得同名正确文件。附加分组如下。

|用途|本地输入与出处|
|---|---|
|阶段一对照|在 `../research-v1` 按该项目 README 复算。将 `../research-v1/data/prices.csv` 放在本阶段 `data/v1_prices.csv`。运行阶段一的分红敏感性生成器后，将 `../research-v1/data/qqq_reconciled_events.csv` 放在 `data/v1_qqq_events.csv`。|
|公司行动核对|按 `data/sources.csv` 内三条 Massive 路径及确切日期、代码，使用读者有权访问的数据连接，将结果导出为 `data/raw/massive_QLD.csv`、`massive_HYG.csv`、`massive_LQD.csv`。HYG 与 LQD 的计算需要 ex_dividend_date、split_adjusted_cash_amount 两列；复现原始哈希需要原完整导出。|
|附加档案与失败响应|完整 `data/check_data.py` 会校验 `data/sources.csv` 列出的每个原始文件，包括 `data/raw/qld_divs.html` 这份当时的 HTTP 404 响应。公开抓取助手只取成功 HTTP 响应；取得完整原始响应后才运行这一逐字节校验。|
|期权资料|正式数值核对 `options/build.py` 使用三个 Cboe CSV 和三个 Yahoo 指数 JSON。最小和完整模式使用同样的官方指标数值。若要复核全部方法资料和原件哈希，另按 `options/README.md` 的来源表准备 `options/raw/` 中的页面和方法 PDF。|
|上市前压力测试|在 `stress/` 运行 `bash fetch.sh inputs` 获取两只基金历史、早期短债报价及纽约联储 EFFR，再执行 `python run.py && python check.py`。原版本数据可用 `sha256sum -c input.sha256` 核验。|
|文献逐文件核验|按 `lit/downloads.tsv` 的 URL、id 和版本准备最终响应至 `lit/<id>.raw`；Crossref 响应使用 `lit/<id>.json`。HTTP 错误返回的原始字节也是档案的一部分。只有拥有匹配快照时，`python lit/verify.py` 才能通过。|

**拥有原始版本的完整输入**且这些文件已就位时，从本阶段根目录运行 `bash reproduce.sh`。它还会检查保留期数据哈希、原始输入哈希、冻结的阶段 A 选择、各账户及压力复算。若用更新的供应商版本，精确哈希或数值一致性断言可能失败。可运行上面的最小计算，对照冻结版汇总结果并记录差异；精确档案核验失败不能算作精确复现。
