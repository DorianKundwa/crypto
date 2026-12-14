"""Walk-forward training: expanding window, retrain every `step` bars, purge gap of H bars so overlapping targets never leak.
Every prediction is out-of-sample w.r.t. the model that made it."""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from . import features as ft

def walk_forward(P, warmup=900, step=270, sub=3, seed=0, verbose=True):
    feats = ft.build(P); y = ft.target(P); X = ft.stack(feats, y)
    cols = list(feats); idx = P["F"].index
    arr = np.full(P["F"].shape, np.nan); colpos = {c: n for n, c in enumerate(P["F"].columns)}
    pos = {t: n for n, t in enumerate(idx)}
    X["bar"] = [pos[t] for t in X.index.get_level_values(0)]
    models = []
    for start in range(warmup, len(idx), step):
        tr = X[(X.bar < start - ft.H) & X.y.notna() & (X.bar % sub == 0)]     # purge gap = H
        if len(tr) < 5000: continue
        m = HistGradientBoostingRegressor(max_depth=4, learning_rate=0.05, max_iter=150, l2_regularization=1.0,
                                          min_samples_leaf=200, random_state=seed).fit(tr[cols], tr.y)
        te = X[(X.bar >= start) & (X.bar < start + step)]
        if len(te): arr[te.bar.values, [colpos[s] for s in te.index.get_level_values(1)]] = m.predict(te[cols])
        models.append((start, m, len(tr)))
        if verbose: print(f"  trained on {len(tr):>7} rows up to bar {start-ft.H}, predicting bars {start}-{start+step}", flush=True)
    return pd.DataFrame(arr, index=idx, columns=P["F"].columns), y, models, cols

def feature_importance(models, cols, X_eval, y_eval, n=8):
    """Permutation importance of the last model on its last window (rough guide to what it learned)."""
    from sklearn.inspection import permutation_importance
    m = models[-1][1]; r = permutation_importance(m, X_eval[cols], y_eval, n_repeats=3, random_state=0)
    return sorted(zip(cols, r.importances_mean), key=lambda x: -x[1])[:n]
