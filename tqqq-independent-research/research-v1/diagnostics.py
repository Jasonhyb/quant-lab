"""Paired holdout inference and descriptive concentration diagnostics (PROTOCOL.md)."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'
SEED = 20261211
REPLICATES = 2000
MEAN_BLOCK = 63


def stationary_means(diff, replicates=REPLICATES, mean_block=MEAN_BLOCK, seed=SEED):
    """Common circular stationary resamples for all log-difference columns."""
    n = len(diff)
    if n < 2 or not np.isfinite(diff).all():
        raise ValueError('Complete aligned daily log differences required')
    rng = np.random.default_rng(seed)
    position = rng.integers(n, size=replicates)
    total = diff[position].copy()
    for _ in range(1, n):
        restart = rng.random(replicates) < 1.0 / mean_block
        position = (position + 1) % n
        position[restart] = rng.integers(n, size=restart.sum())
        total += diff[position]
    return 252.0 * total / n


def drawdown(series):
    """Compute on a pre-trade unit wealth baseline plus the trading-day closes."""
    nav = np.r_[1., (1 + series).cumprod().to_numpy()]
    dd = nav / np.maximum.accumulate(nav) - 1.
    trough = int(np.argmin(dd))
    peak = int(np.flatnonzero(nav[:trough+1] == nav[:trough+1].max())[-1])
    recovered = np.flatnonzero(nav[trough:] >= nav[peak])
    def datelabel(i):
        return series.index[i-1].date().isoformat() if i else 'initial_cash'
    is_below = dd[1:] < 0
    boundaries = np.flatnonzero(np.diff(np.r_[False, is_below, False]))
    spans = boundaries[1::2] - boundaries[::2]
    return dict(max_drawdown=dd.min(), peak=datelabel(peak), trough=datelabel(trough),
                first_recovery=datelabel(trough + recovered[0]) if len(recovered) else '',
                underwater_fraction=is_below.mean(), longest_underwater_sessions=int(max(spans, default=0)))


def read_returns(path):
    daily = pd.read_csv(path, index_col=0, parse_dates=True).sort_index()
    if daily.index.has_duplicates or not np.isfinite(daily.values).all() or daily.min().min() <= -1:
        raise ValueError(f'Invalid daily net returns in {path}')
    return daily


def main():
    winner = json.loads((OUT/'selection.json').read_text())['winner']
    comparators = ['QQQ', 'MATCH']
    drawdowns, annual, inference, top_days = [], [], [], []
    for segment in ['development', 'holdout']:
        daily = read_returns(OUT / f'{segment}_returns.csv')
        logret = np.log1p(daily)
        annual_log = logret.groupby(daily.index.year).sum()
        annual_returns = np.expm1(annual_log)
        annual_returns.index.name = 'year'
        annual.append(annual_returns.reset_index().assign(segment=segment))
        for code in daily:
            drawdowns.append(dict(segment=segment, code=code, **drawdown(daily[code])))
        if segment != 'holdout':
            continue
        diff = logret[comparators].rsub(logret[winner], axis=0)
        intervals = np.quantile(stationary_means(diff.to_numpy()), [.025, .975], axis=0)
        for k, comp in enumerate(comparators):
            d = diff[comp]
            biggest = d.nlargest(5)
            for dt, value in biggest.items():
                top_days.append(dict(comparator=comp, date=str(dt.date()), log_spread=value,
                                     winner_return=daily[winner][dt], comparator_return=daily[comp][dt]))
            per_year = annual_log[winner] - annual_log[comp]
            best_year = per_year.idxmax()
            keep_year = d.index.year != best_year
            inference.append(dict(winner=winner, comparator=comp, samples=len(d),
                                  mean_log_spread_252=252*d.mean(), lower_95=intervals[0,k],
                                  upper_95=intervals[1,k], annual_log_spread_excluding_top5=252*d.drop(biggest.index).mean(),
                                  years_won=int((per_year > 0).sum()), years_total=len(per_year),
                                  best_relative_year=int(best_year),
                                  annual_log_spread_excluding_best_year=252*d[keep_year].mean()))
    pd.DataFrame(drawdowns).to_csv(OUT/'diagnostic_drawdown.csv',index=False)
    pd.concat(annual).to_csv(OUT/'diagnostic_annual.csv',index=False)
    pd.DataFrame(top_days).to_csv(OUT/'diagnostic_top_days.csv',index=False)
    pd.DataFrame(inference).to_csv(OUT/'diagnostic_bootstrap.csv',index=False)
    (OUT/'diagnostic_methods.md').write_text(
        'development 与 holdout 各自以现金起步。逐年收益为日净收益连乘；回撤以起始资金为额外高点，'
        '最长水下以连续低于此前高点的交易日计，期末尚未恢复也计入。\n\n'
        '留出期按同日配对计算 log(1+r候选) 减 log(1+r对照)，表中增长差均为日均差乘252的年化对数增长率差，'
        '单位为小数，与两个 CAGR 的百分点差数值不同。平稳自助法的每个样本从均匀随机交易日开始，'
        '随后每日以1/63概率均匀重启，其余沿原样本向后并在期末环回。两对照共用抽样索引。'
        '种子 20261211，重复 2000 次，取百分位双侧区间。它条件于已选规则和历史市场状态的重复出现；'
        '没有计入未知制度变化、真实成本或未来产品变更。\n\n'
        '事件敏感度删除相对对数增长差最大的5天，或累计相对对数增长差最大的整个日历年，'
        '以剩余日均差乘252重新年化。删除只作归因；没有改变持仓或模拟可交易的跳日策略。\n'
    )


if __name__ == '__main__':
    main()
