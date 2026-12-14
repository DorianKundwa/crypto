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

## Fees: forex vs crypto
**Per round trip, % of notional** (sources: [forex.com](https://www.forex.com/en/markets/pricing/), [EarnForex worked example](https://www.earnforex.com/forum/threads/what-one-eur-usd-trade-really-costs-spread-commission-swap-worked-through.55597/), [Koinly](https://koinly.io/blog/crypto-exchange-with-lowest-fees/), [crypto.news](https://crypto.news/maker-and-taker-fees-compared-across-8-crypto-exchanges/); third-party comparison pages, entry tiers conflict, verify on official fee schedules):
| Venue | Cost | ~Round trip | vs BTC daily vol 2.47% (our data) |
|---|---|---|---|
| EUR/USD standard acct (1.2 pip, $12/lot) | 0.012% | 0.012% | ~3% of a day's move (EURUSD vol assumed ~0.4%/day, unsourced) |
| EUR/USD ECN (0.2 pip + $6/lot) | 0.008% | 0.008% | ~2% |
| Crypto perp, maker 0.02%/side | 0.04% | 0.04% | ~1.6% |
| Crypto perp, taker 0.04-0.05%/side + slippage (our 0.07%/side) | 0.14% | 0.14% | ~5.7% |
| Crypto spot retail 0.10%/side | 0.20% | 0.20% | ~8% |
Crypto taker costs are ~12-17x forex in raw %, but only ~2x per unit of volatility; crypto MAKER perp costs ~ forex-level per unit of vol. Forex extra costs: swap/rollover nightly, spread widening at rollover/news, 30:1 leverage cap.
**Forex is not an easy escape:** ~70% median of retail CFD accounts lose money per broker risk warnings (74-89% in ESMA's 2018 analysis; [FCA](https://www.fca.org.uk/news/press-releases/fca-warns-investors-cfds-risk-losing-out-protections), [aggregator](https://www.theinvestorscentre.co.uk/trading/statistics/cfd-trading/)); academic edges are carry (robust but crash-prone, data-snooping caveat) and currency momentum (up to ~10%/yr gross, cut significantly by spreads) ([Menkhoff et al.](https://www.journals.uchicago.edu/doi/10.1086/658309)).

**Our test: what if crypto fees were forex-cheap?** (6 coins, 1h, 2024-2026, net %/yr)
| Strategy | 0.004%/side (forex-like) | 0.02% | 0.03% | 0.07% (retail taker) |
|---|---|---|---|---|
| momentum 4h | -22 | -70 | -101 | -222 |
| reversal 4h | -2 | -51 | -81 | -202 |
| ORB 2h | -18 | -30 | -37 | -66 |
| VWAP reversion | -20 | -25 | -28 | -41 |
| VWAP flipped | +18 | +13 | +10 | -3 |
| RSI reversion | -20 | -22 | -24 | -29 |
| RSI flipped | +19 | +17 | +16 | +10 |
| Donchian 48/24 | +13.5 | +10 | +7.5 | -1.7 |
| taker flow | -4 | -30 | -46 | -110 |
Lower fees rescue only strategies that already have a small gross edge (flipped VWAP/RSI, Donchian); most stay negative even at forex-level costs. Fees are necessary to fix, not sufficient.

## Sports betting and prediction markets (research only; no code/data yet)
**Sports betting.** Standard -110/-110 lines imply 52.38% each (4.76% overround), so you need >52.4% wins just to break even (arithmetic, not sourced). Evidence is mixed: NFL spread market economically efficient ([Helsinki thesis](https://helda.helsinki.fi/server/api/core/bitstreams/db1e1612-b57e-4d2b-84d2-4c2c68962e29/content)); MLB in-play/line moves overreact, giving sophisticated bettors a statistical edge ([Management Science](https://pubsonline.informs.org/doi/fpi/10.1287/mnsc.2022.00456); [Harvard thesis](https://dash.harvard.edu/server/api/core/bitstreams/24950429-b1b7-4372-a029-1b68de1872e3/content)). Closing-line value is the practitioner yardstick (practitioner material). Not found: share of profitable bettors. General knowledge, unsourced here: books limit/ban winning accounts, which caps capacity.
**Prediction markets.** [Kalshi study (Burgi, Deng, Whelan)](https://www.ifo.de/en/cesifo/publications/2025/working-paper/makers-and-takers-economics-kalshi-prediction-market): takers lose ~32% on average, makers ~10%, average contract return ~-22% after fees; clear favourite-longshot bias (longshots win less often than priced), much stronger for takers. Cross-platform: [Le 2026](https://arxiv.org/html/2602.19520v1) (292M trades, Kalshi+Polymarket) confirms bias patterns, partly replicated on Polymarket. Maker/taker split only available for Kalshi.
**LLM forecasting.** [ForecastBench](https://arxiv.org/pdf/2409.19839v3): superforecasters Brier ~0.096 vs public ~0.121, best LLM ~0.13 (later reports ~0.12): LLMs ~ general public, below superforecasters. An LLM is unlikely to beat market prices; any edge would be speed on news.
**Legal status unsettled in US** ([SI](https://www.si.com/prediction-markets/reviews/kalshi-vs-polymarket), [Legal Sports Report](https://www.legalsportsreport.com/prediction-markets/polymarket-vs-kalshi/)): state gambling-law rulings vs Kalshi sports contracts in several states; NY AG suit against Polymarket US (Sept 2026, per one review). Check jurisdiction before anything. Fee/availability figures come from affiliate comparison sites.
**Candidate tests (needs data hosts): ** (1) calibration by price bucket on resolved markets and a maker-side "sell longshots / buy favourites" simulation net of fees; (2) cross-platform price gaps; (3) news-speed overlay using our collector. Not searched: API terms, arbitrage permissibility.

## Chart analysis (technical analysis)
[Lo-Mamaysky-Wang (NBER)](https://www.nber.org/system/files/working_papers/w7613.pdf): kernel-detected patterns carry some incremental information in US stocks 1962-96, but the paper computed no trading returns. [Osler (NY Fed)](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr42.pdf): head-and-shoulders trading is unprofitable (noise). [Savin et al.](https://www.biz.uiowa.edu/faculty/gsavin/papers/HSrevision_paw_10%2019%2006.pdf): HS has some predictive power (magnitude not confirmed). Not found: after-cost, data-snooping-corrected, or crypto evidence. Discretionary chart reading cannot be backtested and invites hindsight bias; only rule-coded versions can. Our rule-coded chart tools (MA cross, Donchian, RSI, VWAP, ORB): see day-trading results, most negative net, best ~+10-13%/yr at low fees.

## Prop-firm challenges / funded accounts
**Evidence** (affiliate/trade-press sources, no audited data): pass rates 5-14% ([Fortunly](https://fortunly.com/statistics/prop-firm-challenge-pass-rate-statistics/)); ~1 in 20 pass; ~7% of buyers ever paid (FPFX data, 300k+ accounts), ~45% of funded traders get >=1 payout ([QuantVPS](https://quantvps.com/blog/prop-firm-statistics), [Audacity](https://audacity.capital/trading-guides/prop-firm-pass-rate/)); Topstep 16.8% account-level; fees collected exceed payouts overall. Rules: 3-8% max drawdown, 3-5% daily loss, 25% consistency rule common (10 of 22 crypto firms), many ban or restrict EAs/bots ([cTrader FAQ](https://ctrader.com/faq/prop-firms), [Funded Daily](https://intercom.help/funded-daily/en/articles/16798753-1-step-challenge-rules-guidelines)). [MyForexFunds CFTC fraud case dismissed with prejudice](https://www.financemagnates.com/forex/myforexfunds-hints-at-comeback-after-winning-legal-battle-against-cftc/) (June 2025); no new federal prop-firm rules found.
**Monte Carlo** (`tradingbot/propfirm.py`; $100k acct, $500 fee, +8% target, 8% static DD, 5% daily loss, 30 days, 80% split, withdraw at +5%; all assumptions):
| daily vol / Sharpe | plain rules EV | +25% consistency rule EV |
|---|---|---|
| 1% / 0 | $0 (pass 13.6%) | -$290 (pass 8.9%) |
| 1% / 1.0 | +$529 | -$34 |
| 2% / 0 | +$1,539 (pass 41%) | -$178 (pass 10.6%) |
| 2% / 1.0 | +$2,867 | +$355 (pass 15%) |
| 4% / 0 | +$1,150 | -$474 (pass 3.5%) |
The payoff is a call option (risk = fee only). With plain rules even zero-edge high-vol gambling is +EV, which is why firms add consistency/min-day/trailing-DD/ban-EA rules; with a 25% consistency rule pass rates fall to 9-15% (matching public 5-14%) and EV is positive only with a sustained Sharpe ~1. We have not found one. Caveats: Gaussian returns, no costs/slippage, no reset or monthly fees, rules vary and change.

## Learning from traders who make money (public data only; no individuals named)
**Evidence on skill persistence:** [Barber-Lee-Liu-Odean (Taiwan day traders)](https://ideas.repec.org/a/eee/finmar/v18y2014icp1-24.html): the top 500 predicted winners earned +38 bps/day after fees vs -29 for the bottom, but <1% of day traders predictably profit net of fees; [>75% quit within two years](https://www.econ.puc-rio.br/uploads/adm/seminarios/Learning_fast_or_slow_180606.pdf). Copy-trading backtests are routinely biased (ranking by last month's PnL then testing the same month; leaderboard quirks) ([Hyperdash](https://hyperdash.com/learn/backtest-copying-top-traders-hyperliquid), [Protos](https://protos.com/hyperliquid-leaderboards-confuse-traders-as-hype-hits-all-time-high)). A pre-registered Hyperliquid study of copy-trading blow-up warnings exists ([arXiv](https://arxiv.org/pdf/2611.27988)); I did not confirm its findings.
**Our test: Hyperliquid public leaderboard, 47,912 wallets, snapshot 2026-12-14** (`tradingbot/smartmoney.py`):
- 41% of wallets have positive all-time PnL (median -$5.4k); top 1% earn 61% of positive PnL, top 0.1% earn 26%; only 15.5% were positive in the last 30 days.
- Persistence: rank by PRIOR PnL (all-time minus last 30d), outcome = last 30d. Active wallets (n=19,520): Spearman 0.20 (PnL) / 0.27 (return on account). Top prior-PnL decile: 42.5% positive vs 22% for the bottom; top 200: 57% positive, median +2.3% vs 31% / -4.9% for all active. Mean returns are dominated by outliers. Short horizon: PnL days 8-30 vs last 7d correlation 0.02 (none).
- Caveats: single snapshot; survivorship in the leaderboard; "all-time" window definition unverified; includes market makers/vaults/arbitrageurs whose edge is not copyable; leaderboard values can be unreliable.
- Sample of 14 top wallets' latest 2,000 fills: heterogeneous: apparent market makers/vaults (near-100% win rates, ~zero closed PnL), stock/commodity perp traders, inactive wallets. 2,000 fills cover hours to weeks, too little to infer strategies. Not copyable as-is.
**Turtle trend system (documented method), `tradingbot/turtle.py`**, liquid top-30 perps, daily, long/short, inverse-vol weights, gross<=1x, funding and 0.07%/side costs, 2024-2026: System 1 (20/10) +10.8%/yr, vol 28.5%, Sharpe 0.38, maxDD 27.8%, halves 0.43/0.35 (0% cost: 18.0%, Sharpe 0.63); System 2 (55/20) -0.4%/yr (halves -0.31/+0.59); BTC buy&hold +9.8%/yr, Sharpe 0.21, maxDD 53% over same days. Majors-only S1 +17.9%/yr but Sharpe 0.34, DD 47%. CTA context: SG Trend -9.3% YTD to Apr 2025; Barclay CTA Sharpe ~0.1+/-0.3 since 2009 ([CME](https://www.cmegroup.com/education/files/trends-not-dead-babbedge-kerson-2019.pdf), [Hedgeweek](https://hedgeweek.com/news/ctas-stage-comeback-further-gains)). Turtle parameters differ across sources; verify against Faith's book.
**Forward test started:** `python3 -m tradingbot.smartmoney --init --top 100` then `--loop 3600` logs net long/short exposure of historically profitable wallets by coin; after 4-8 weeks we can test whether it predicts returns.
