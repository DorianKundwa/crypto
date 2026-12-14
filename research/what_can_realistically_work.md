# What can realistically work (small retail account) — evidence-ranked

## Tier A: real premia, modest, defensible
1. **Basis/carry + stablecoin yield as the base sleeve.** Our data: funding fell from ~13%/yr (2024H1) to ~0-5%. Ethena's sUSDe went from >20% to ~3.5-4.5% (Messari, via search; unverified) = roughly T-bill level, with extra counterparty/depeg risk. Role: parking cash, not alpha.
2. **Bitcoin/crypto variance risk premium (selling options).** [Almeida et al.](https://arxiv.org/html/2410.15195v2): BTC VRP ~0.14 vs ~2% for S&P (Deribit 2017-2022). Largest persistent premium found, but short-vol has fat left tails and **no net-of-cost strategy backtest found**. Needs Deribit history (not yet available here) and paper trading first.
3. **Trend-following as drawdown control.** [CTREND, JFQA](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/S0022109024000747) survives costs; Han-Kang-Ryu: time-series momentum real, mostly in bull markets; window choice matters a lot. **Our quick test (6 coins, daily, 2024-2026, 1,065 days):** equal-weight buy&hold 24.8%/yr, Sharpe 0.42, maxDD 65.7%; trend 10/50 long-only 28.4%/yr, Sharpe 0.78, maxDD 37.5% (but 2nd-half Sharpe only 0.10); 20/100: 7.2%/yr, maxDD 31.6%; 30/150 and 50/200 negative; long/short negative. => halves drawdown, return advantage NOT reliable, strongly parameter-sensitive. (Inverse-vol variant in that test was mis-scaled — ignore.)

## Tier B: plausible, unproven
- Cross-sectional short-term reversal/momentum on liquid coins ([Liu-Tsyvinski-Wu](https://www.nber.org/papers/w25882.pdf)); size premium may be an artifact of non-investable microcaps ([analysis](https://sstoeckl.github.io/crypto_data/results.html), not peer reviewed).
- News/event overlay as a risk filter (needs our own logged data; nothing to backtest yet).
- Low-turnover allocation with rebalancing bands + volatility overlay ([Stanford/Boyd](https://stanford.edu/~boyd/papers/pdf/stock_bond_gold_portfolios.pdf)): modest, mixed out-of-sample.

## Tier C: avoid
Intraday day trading (our tests: all lose after costs; 97% of retail day traders lose), whale/"smart money" following (no rigorous evidence), chasing highest funding without basis control (lost money in our first full-universe run), leverage, anything promising "all the time" profits.

## Realistic expectations
Single-digit to low-double-digit %/yr with real drawdowns, from diversifying 2-3 weak edges, tiny costs, volatility-based sizing and strict risk limits. The bot's value = discipline, execution, logging, re-validation — not a magic signal.

---
## Follow-up results (all reproducible from the repo; data 2024-01 -> 2026-11)

**Cross-sectional reversal/momentum, top-30 liquid perps, long/short, weekly** (`tradingbot/xsection.py`): no edge. Reversal 1w: -24%/yr (Sharpe -0.7); reversal 3d: -8.5%; momentum 4w: +2.5% (Sharpe 0.07, 2nd half -0.8); momentum 12w: -23%. ~34% vol, 45-70% drawdowns. Not investable in this period.

**Weekly BTC short options** (`tradingbot/options.py`, Deribit DVOL as IV + BTC settlement path; approximations: 30d IV for 7d options, no skew):
- Implied 49.4 vs realised 44.8 vol pts (IV > RV in 75% of weeks): a premium exists but is thin.
- 25-delta cash-secured put: +7.2%/yr option P&L, Sharpe 0.42, win 82%, worst week -18.2%, maxDD 19.7%. With a 30% spread haircut: -3.8%/yr. 2nd half of sample negative.
- Covered call 25d: 18.2%/yr vs BTC 22.9% (vol 37% vs 48%). Short ATM straddle: -6%/yr, DD 44%.
- Verdict: edge is real but smaller than costs can swallow; the paper's "VRP 0.14" is not reproducible in net terms with this crude model.

**Portfolio layer** (`tradingbot/sleeves.py`, `portfolio_layer.py`): sleeves carry / trend / options are nearly uncorrelated (0.03-0.05).
| Allocation | Return/yr | Vol | Sharpe | MaxDD |
|---|---|---|---|---|
| carry sleeve alone | 3.3% | 0.7% | 4.6 | 0.6% |
| trend sleeve alone | 18.4% | 33% | 0.55 | 33% |
| options sleeve alone | 5.5% | 17% | 0.32 | 20% |
| inverse-vol (90% carry), 10% vol target | 4.6% | 1.6% | 2.8 | 1.4% |
| equal capital, 10% vol target | 5.6% | 9.8% | 0.57 | 13.8% |
| equal capital, 20% vol target | 8.1% | 11.7% | 0.69 | 14.4% |
| BTC buy&hold | 23.3% | 46.7% | 0.50 | 53% |
Second-half (2025-10 onward) returns ~0 for every portfolio variant. Inverse-vol is safe but ~= T-bill returns (Sharpe is flattering because risk-free ~4% is not subtracted).

**Infrastructure added:** `collector.py` (live RSS news log with first-seen timestamps; Cointelegraph + Decrypt work, CoinDesk 429s), `paper_run.py` (daily paper-trading ledger for the trend sleeve, spot prices only, no orders), fix so untagged headlines never veto a coin.

## Can we "reverse the losing strategies"? (`python3 -m tradingbot.demo_flip`, log `flip_results.log`)
Flipping only helps if the GROSS signal is anti-predictive; fees hurt both directions. Test: choose flip from the first 60%/half, judge on the rest.
- Day trading: sign was **unstable** for momentum-4h (IS -43 gross, OOS +40), ORB (IS -31, OOS +8), taker-flow (IS -12, OOS +23): flipping made OOS worse. Only VWAP-reversion and RSI-reversion had a consistent negative gross sign (IS -18/-23, OOS -20/-15); flipped they earn ~+20/+15 gross, but only about -1.5%/+4.8%/yr net at 0.07%/side and +11%/+10% at 0.03%/side.
- Cross-section: flips "worked" for 1w and 12w, but their in-sample gross was ~0 (-3.9, -1.0), so there was no basis for the flip; the kept signals (3d reversal, 4w momentum) lost 27-35%. OOS gross swings of +/-30-40% are ~1 standard error at 34% vol over ~1 year => noise.
- Verdict: reversal is not a free lunch. Candidates worth paper-testing only: flipped VWAP/RSI (=breakout/trend-follow with few trades). Not deployable evidence.
