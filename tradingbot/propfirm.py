"""Monte-Carlo of a typical prop-firm challenge + funded phase. ALL RULE VALUES ARE ASSUMPTIONS (typical ranges from firm help pages):
account 100k, fee 500, target +8%, static max drawdown 8% of initial, daily loss limit 5%, 30-day challenge, then funded phase (90 days,
same drawdown rule, withdraw whenever profit >= 5%, 80% split, balance resets to initial). Returns are Gaussian with given annualised
Sharpe and daily vol; intraday path simulated with `sub` steps/day so breaches inside a day are caught. Fees are paid per attempt."""
import numpy as np

def simulate(sigma_d=0.02, sharpe=0.0, n=20000, fee=500, acct=100_000, target=0.08, dd=0.08, daily=0.05, days=30, fdays=90,
             wd=0.05, split=0.8, sub=6, seed=0, consistency=None, min_days=0):
    rng = np.random.default_rng(seed); mu = sharpe * sigma_d / np.sqrt(365)
    step_mu, step_sd = mu / sub, sigma_d / np.sqrt(sub)
    def phase(n, ndays, goal):
        bal = np.zeros(n); alive = np.ones(n, bool); hit = np.zeros(n, bool); day_start = bal.copy(); paid = np.zeros(n); best = np.zeros(n)
        def ok(b):   # consistency rule: best single day <= `consistency` x total profit (and enough trading days)
            c = np.ones(n, bool) if consistency is None else (best <= consistency * np.maximum(b, 1e-12))
            return c & (d + 1 >= min_days)
        for d in range(ndays):
            day_start = bal.copy()
            for s in range(sub):
                bal = np.where(alive, bal + step_mu + step_sd * rng.standard_normal(n), bal)
                breach = alive & ((bal <= -dd) | (bal - day_start <= -daily))
                alive &= ~breach
                best = np.maximum(best, bal - day_start)
                if goal is not None: hit |= alive & (bal >= goal) & ok(bal)
                if goal is None:                                       # funded: withdraw at +wd (if rules satisfied), reset balance
                    w = alive & (bal >= wd) & ok(bal); paid += np.where(w, bal * split * acct, 0); bal = np.where(w, 0.0, bal); best = np.where(w, 0.0, best)
            if goal is not None: alive &= ~hit
        return alive, hit, paid
    _, passed, _ = phase(n, days, target)
    m = int(passed.sum())
    paid = np.zeros(0)
    if m: _, _, paid = phase(m, fdays, None)
    ev = -fee + (passed.mean()) * (paid.mean() if m else 0)
    return {"pass_%": round(passed.mean() * 100, 1), "mean_payout_if_funded": round(float(paid.mean()) if m else 0), "EV_per_attempt": round(ev),
            "ROI_on_fee_%": round(ev / fee * 100), "paid_anything_%": round(float((paid > 0).mean()) * passed.mean() * 100, 1) if m else 0}
