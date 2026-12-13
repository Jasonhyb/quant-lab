"""Paired inference on frozen historical paths. Run from the stage2 directory."""
from pathlib import Path

import numpy as np
import pandas as pd

HISTORY = Path("out/history")
B = 3000
SEED = 20261213
DAYS = 252
BUDGETS = (25, 40, 55)
BLOCKS = (21, 63, 126)


def draws(daily_diffs, length, blocks=B):
    """Each resample has n rows; circular fixed-length blocks and a trimmed tail."""
    n, k = daily_diffs.shape
    if not 1 <= length <= n:
        raise ValueError("Invalid block length")
    rng = np.random.default_rng(np.random.SeedSequence([SEED, length]))
    # Circular block at the last date can use the first length-1 sample dates.
    ring = np.concatenate([daily_diffs, daily_diffs[:length-1]], axis=0)
    cs = np.vstack([np.zeros((1, k)), np.cumsum(ring, axis=0)])
    pos = np.arange(n)
    block_sum = cs[pos + length] - cs[pos]
    whole, tail = divmod(n, length)
    starts = rng.integers(0, n, size=(blocks, whole + int(tail > 0)))
    means = np.empty((blocks, k))
    # Keep largest intermediate <= 32 * #blocks-per-path * #comparisons.
    for first in range(0, blocks, 32):
        rows = starts[first:first+32]
        total = block_sum[rows[:, :whole]].sum(axis=1)
        if tail:
            extra = rows[:, -1]
            total += cs[extra + tail] - cs[extra]
        means[first:first+len(rows)] = DAYS / n * total
    return means


def concentration(logs, dates):
    years = dates.year.to_numpy()
    year_rows, rows, drops = [], [], []
    for name in logs.columns:
        values = logs[name].to_numpy()
        by_year = pd.Series(values).groupby(years).sum()
        best_year = by_year.idxmax()
        # Stable sort makes date choice deterministic on ties.
        top5 = np.argsort(-values, kind="stable")[:5]
        keep = np.ones(len(values), dtype=bool)
        keep[top5] = False
        for j, idx in enumerate(top5):
            drops.append(dict(pair=name, rank=j+1, date=dates[idx], log_diff=values[idx]))
        for year, value in by_year.items():
            period = years == year
            year_rows.append(dict(pair=name, year=year, observations=period.sum(),
                                  sum_log_diff=value, relative_wealth_gain=np.expm1(value),
                                  annualized_log_diff=DAYS*values[period].mean()))
        rows.append(dict(pair=name, base=DAYS*values.mean(), best_year=best_year,
                         best_year_log_diff=by_year.max(),
                         ex_best_year=DAYS*values[years != best_year].mean(),
                         best_five_log_diff=values[top5].sum(),
                         ex_best_five=DAYS*values[keep].mean(),
                         positive_years=(by_year > 0).sum(), n_years=len(by_year)))
    pd.DataFrame(year_rows).to_csv(HISTORY/"infer_annual.csv", index=False)
    pd.DataFrame(rows).to_csv(HISTORY/"infer_concentration.csv", index=False)
    pd.DataFrame(drops).to_csv(HISTORY/"infer_removed_days.csv", index=False)


def paired(logs):
    differences = logs.to_numpy()
    center = differences.mean(axis=0)*DAYS
    fwer_alpha = .05
    tail = fwer_alpha / (2 * logs.shape[1])
    rows = []
    for block in BLOCKS:
        distribution = draws(differences, block)
        deviation = distribution - center
        lower, upper = np.quantile(deviation, [tail, 1-tail], axis=0)
        for col, mean, left, right in zip(logs.columns, center, center-upper, center-lower):
            rows.append(dict(pair=col, block=block, B=B, seed=SEED,
                             annual_log_diff=mean, fwer95_lower=left, fwer95_upper=right,
                             relative_annual_gain=np.expm1(mean)))
    pd.DataFrame(rows).to_csv(HISTORY/"infer_paired.csv",index=False)


def snooping(logs, reference):
    # Single-step bootstrap max-t critical value and adjusted two-sided p-values.
    diff = logs.drop(columns=reference).subtract(logs[reference], axis=0)
    x = diff.to_numpy()
    estimator = x.mean(axis=0) * DAYS
    boot = draws(x,63)
    se = boot.std(axis=0,ddof=1)
    varying = se > 1e-12
    if not varying.any():
        raise ValueError("All candidate differentials degenerate")
    max_stats = np.abs((boot[:,varying]-estimator[varying]) / se[varying]).max(axis=1)
    critical = np.quantile(max_stats,.95)
    adjusted = np.full(len(se),np.nan)
    for j in np.flatnonzero(varying):
        obs = abs(estimator[j]/se[j])
        adjusted[j] = (1 + np.count_nonzero(max_stats >= obs)) / (1+B)
    df = pd.DataFrame(dict(name=diff.columns,reference=reference,annual_log_diff=estimator,
                           se=se,sim95_lower=estimator-critical*se,
                           sim95_upper=estimator+critical*se,adjusted_p=adjusted,
                           degenerate=~varying,critical=critical,B=B,seed=SEED))
    df.loc[~varying,["sim95_lower","sim95_upper"]] = np.nan
    df.to_csv(HISTORY/"infer_snooping.csv", index=False)


def main():
    with np.load(HISTORY/"base.npz",allow_pickle=False) as raw:
        dates = pd.to_datetime(raw["dates"].astype(str))
        # Historical deployment only; never read or score the short forward file.
        include = (dates.year >= 2018) & (dates.year <= 2025)
        names = raw["names"].astype(str).tolist()
        returns = pd.DataFrame(raw["ret"][include],index=dates[include],columns=names)
    assert returns.index.is_unique and returns.index.is_monotonic_increasing
    assert len(returns) and set(returns.index.year)==set(range(2018,2026))
    assert returns.columns.is_unique and np.isfinite(returns).all().all() and (returns > -1).all().all()
    logs = np.log1p(returns)
    comparisons = {f"dyn{b}-{kind}{b}":logs[f"dyn{b}"]-logs[f"{kind}{b}"]
                   for b in BUDGETS for kind in ("sta","vol")}
    d = pd.DataFrame(comparisons)
    paired(d)
    concentration(d,d.index)
    catalog = pd.read_csv(HISTORY/"catalog.csv")
    dyn = catalog.loc[~catalog.family.isin(["S", "B"]),"name"].tolist()
    reference = "V21M"
    if reference not in dyn:
        raise KeyError("Full-scale V21M reference missing: check catalog naming")
    snooping(logs[dyn],reference)


if __name__ == "__main__":
    main()
