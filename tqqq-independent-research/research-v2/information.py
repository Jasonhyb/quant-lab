"""Forecast diagnostics only. Run from the project root with a single BLAS thread."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from strategies import features, table

OUT = Path('out/history')
RIDGE = .01
HORIZONS = (1, 5, 21)


def signals(prices):
    p, opt, _, sig, _ = features(prices)
    return pd.DataFrame({
        'rv': np.log(sig ** 2),
        'vxn': np.log(opt.VXN / 100),
        'curve': np.log(opt.VIX / opt.VIX3M),
        'credit': np.log(p.HYG / p.LQD).diff(63),
        'breadth': np.log(p.RSP / p.SPY).diff(63),
        'drawdown': p.QQQ / p.QQQ.rolling(126).max() - 1,
        'momentum5': np.log(p.QQQ).diff(5),
        'trend': np.log(p.QQQ / p.QQQ.rolling(200).mean()),
    })


def labels(price, h):
    ret = price.pct_change(fill_method=None)
    var = ret.pow(2).rolling(h).sum().shift(-h) * (252. / h)
    log_gain = np.log(price).diff(h).shift(-h)
    # Preserve unavailable labels rather than counting them as negative outcomes.
    up = (log_gain > 0).astype(float).where(log_gain.notna())
    last_day = pd.Series(price.index, index=price.index).shift(-h)
    return pd.DataFrame(dict(var=var, gain=log_gain, up=up, end=last_day))


def learn(X, y, kind):
    centre = y.mean()
    start = np.zeros(X.shape[1])
    start[0] = np.log(centre) if kind == 'variance' else np.log(centre/(1.-centre))

    def objective(beta):
        a = X @ beta
        if kind == 'variance':
            ratio = y * np.exp(-a)
            loss, error = a + ratio, 1. - ratio
        else:
            loss, error = np.logaddexp(0., a) - y*a, expit(a) - y
        penalty = .5 * RIDGE * np.dot(beta[1:], beta[1:])
        grad = X.T @ error / len(y)
        grad[1:] += RIDGE * beta[1:]
        return loss.mean() + penalty, grad

    solution = minimize(objective, start, jac=True, method='L-BFGS-B', options={'ftol':1e-12,'gtol':1e-7})
    if not solution.success:
        raise RuntimeError(solution.message)
    return solution.x


def losses(obs, f, p):
    return pd.DataFrame(dict(mse=(obs['var']-f)**2,
                             qlike=np.log(f)+obs['var']/f,
                             brier=(obs.up-p)**2,
                             accuracy=((p>.5)==(obs.up>.5)).astype(float)), index=obs.index)


def run():
    prices = table('data/prices_through_2025.csv')
    assert prices.index[-1].year == 2025 and prices.index.is_unique and prices.index.is_monotonic_increasing
    feats = signals(prices)
    cols = feats.columns
    variants = {'rv_calibrated':['rv'], 'all':list(cols)}
    variants.update({f'omit_{s}':list(cols.drop(s)) for s in cols.drop('rv')})
    all_loss, all_corr, coeff, splits = [], [], [], []
    for h in HORIZONS:
        df = pd.concat([feats, labels(prices.QQQ,h)],axis=1).loc['2011':].dropna()
        for yr in range(2018,2026):
            test = df.loc[str(yr)]
            assert not test.empty
            train = df[df.end < test.index[0]]
            assert train.end.max() < test.index.min() and train.index[-1] < train.end.max()
            splits.append(dict(h=h,year=yr,train_n=len(train),train_first=train.index[0].date(),
                               train_last=train.index[-1].date(), last_label_end=train.end.max().date(),
                               test_first=test.index[0].date(),test_last=test.index[-1].date(),test_n=len(test)))
            mu, sd = train[cols].mean(), train[cols].std(ddof=0)
            Z = ((df[cols]-mu)/sd).clip(-6,6)
            pred = {'persistence': (np.exp(test.rv), np.repeat(train.up.mean(),len(test)))}
            for key, used in variants.items():
                X = np.column_stack((np.ones(len(train)),Z.loc[train.index,used]))
                U = np.column_stack((np.ones(len(test)), Z.loc[test.index,used]))
                b = learn(X,train['var'].to_numpy(),'variance')
                d = learn(X,train.up.to_numpy(),'direction')
                pred[key] = np.exp(U@b), expit(U@d)
                for j,feature in enumerate(['intercept']+used):
                    coeff.append(dict(h=h,year=yr,model=key,feature=feature,variance=b[j],direction=d[j],
                                      train_mean=mu.get(feature,np.nan),train_sd=sd.get(feature,np.nan)))
            for key,(f,p) in pred.items():
                l = losses(test, f,p).assign(model=key,h=h,year=yr)
                all_loss.append(l)
        test = df.loc['2018':'2025']
        c = test[list(cols)+['var','up','gain']].corr(method='spearman')
        for k in cols:
            all_corr.append(dict(h=h,feature=k,n=len(test),rho_variance=c.loc[k,'var'],
                                 rho_direction=c.loc[k,'up'],rho_return=c.loc[k,'gain']))
    daily = pd.concat(all_loss)
    metrics = ['qlike','mse','brier','accuracy']
    annual = daily.groupby(['h','year','model'])[metrics].mean()
    aggregate = daily.groupby(['h','model'])[metrics].mean()
    diff = aggregate.subtract(aggregate.xs('all',level='model'),level='h')
    diff.columns = ['delta_'+k for k in diff.columns]
    pd.concat([aggregate,diff],axis=1).to_csv(OUT/'info_summary.csv')
    annual.to_csv(OUT/'info_annual.csv')
    pd.DataFrame(all_corr).to_csv(OUT/'info_ranks.csv',index=False)
    pd.DataFrame(coeff).to_csv(OUT/'info_coefficients.csv',index=False)
    pd.DataFrame(splits).to_csv(OUT/'info_splits.csv',index=False)


if __name__ == '__main__':
    run()
