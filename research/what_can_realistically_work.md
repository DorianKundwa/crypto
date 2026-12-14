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
