# Strategy families and evidence

| Strategy | Evidence found | Caveats |
|---|---|---|
| Perp funding / basis carry | Strongest: [He & Manela](https://arxiv.org/abs/2212.06888) find perp deviations larger than FX, shrinking as markets mature | Not risk-free; margin/liquidation risk; one cross-exchange study: only ~40% of top opportunities profitable after costs |
| Basis / basis-momentum factors | Significant excess returns in a futures study | Profit nearly vanishes at 1-month hold / 5-month lookback; horizon-sensitive |
| Time-series momentum | Futures study: not significant across holds | Regime-dependent |
| Mean reversion (daily, cross-sectional) | [arXiv 1903.06033](https://arxiv.org/abs/1903.06033) reports effect | Not peer-reviewed, no OOS evidence |
| News as filter/veto on technical strategy | Design idea; no benchmark found | Most robust to build; needs own timestamped news log to backtest |
| Listing/delisting event trades | Unverified | Highly competitive, latency-sensitive |
| LLM-sentiment + RL | Papers exist (see sources.json) | No benchmark found beating simple baselines; FinGPT untested live per paper |

Discard: unsourced return claims (e.g. FinanceFeeds "31.96% momentum") — not verifiable.

## Backtest hygiene (must-do)
Fees+slippage, no look-ahead (LLMs leak future knowledge), purged walk-forward CV, out-of-sample + paper trading before capital.
