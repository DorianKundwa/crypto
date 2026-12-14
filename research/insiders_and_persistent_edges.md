# Insider-data signals, "smart money", and which edges persist

**Legal boundary:** only PUBLIC, lawfully disclosed data is used (SEC Form 4 filings, on-chain wallet data).
Trading on material non-public information is illegal and is out of scope. Naming specific individuals as "profitable insiders" is
also avoided: public filings are noisy, and past profits are not evidence of repeatable skill.

## Insider filings (equities, SEC Form 4) — public, lagged
| Claim | Source | Quality |
|---|---|---|
| Open-market insider *purchases* earn >6%/yr abnormal; sales earn ~nothing | Jeng–Metrick–Zeckhauser, via [Interactive Brokers summary](https://www.interactivebrokers.com/campus/traders-insight/securities/stocks/what-corporate-insider-buying-can-tell-investors-evidence-from-academic-research/) | Secondary; verify original paper |
| Cluster buys (several insiders within ~2 days) beat solitary buys (~3.8% vs 2% over 21 days) | Alldredge & Blank 2019, via [Alpha Architect](https://alphaarchitect.com/insider-trading-signals/) | Secondary |
| Much of the alpha is gone by the time the filing is public (prior-day excess +1.6%; same/next-day ~0) | [Alpha Architect 2026](https://alphaarchitect.com/insider-trading-signals/), [IBKR note](https://www.interactivebrokers.com/campus/ibkr-quant-news/when-insider-trading-signals-reach-you-the-alpha-is-already-gone/) | Secondary; one 70–80% pre-disclosure claim unverified |
**Takeaway:** a real but small, decaying, equities-only signal. Crypto has no Form 4 equivalent.

## Crypto "smart money" / whale following
No peer-reviewed profitability study found. Evidence is vendor marketing, one 100-wallet 30-day observation with survivorship bias
([TechBullion](https://techbullion.com/?p=750559), self-described non-rigorous), and a cautionary anecdote ([KuCoin](https://www.kucoin.com/blog/in-will-crypto-whales-always-win-the-myth-of-following-smart-money-in-2026)).
Academic framing: persistence of wallet skill and copy-trade replicability are [under-studied](https://arxiv.org/pdf/2610.34754).
Trade is usually visible only after price reacts. **Verdict: unproven; do not size real money on it.**

## Which strategy families persist? (what the evidence supports)
- Decay is the norm: publication year explains ~30% of Sharpe decay; capacity attracts capital ([Falck–Rej–Thesmar](https://arxiv.org/pdf/2105.01380) and related); live results of marketed strategies are well below backtests.
- Crypto trend/momentum has the best academic support ([CTREND, JFQA](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/S0022109024000747)) but is regime-dependent.
- Equity factor premia do not transfer cleanly to crypto ([thesis](https://projekter.aau.dk/projekter/files/839386480/master_thesis_final2026.pdf)).
- No source found on market-making persistence/capacity. Firms' actual strategies (Renaissance, Jane Street, etc.) are proprietary; public claims are marketing.
- **No strategy is profitable "all the time."** Robust practice = diversify across uncorrelated edges, size by volatility, cut costs, and re-validate continuously.

## Day trading
**Evidence:** Retail day trading loses money overwhelmingly. [Chague et al.](https://papers.ssrn.com/sol3/papers....act_id%3D3423101): 97% of Brazilian futures day traders who persisted 300+ days lost money, 0.4% earned more than a bank teller, and no learning was found
([Bloomberg coverage](https://www.bloomberg.com/news/articles/2020-08-15/day-traders-in-brazil-study-would-ve-done-better-with-9-to-5-job); [Quantpedia summary](https://quantpedia.com/retail-day-trading-is-an-uphill-battle/)). Other markets: ~19–36% profitable net of fees (secondary citations).
Best-supported crypto intraday effect: [Bitcoin intraday time-series momentum](https://research.birmingham.ac.uk/en/publications/bitcoin-intraday-time-series-momentum/), strongest in high-volume/volatility sessions.
Time-of-day effects are unstable ([Baur et al.](https://ideas.repec.org/a/eee/finlet/v31y2019icp78-92.html)). No academic support found for ORB or VWAP reversion in crypto.

**Our backtest** (`python3 -m tradingbot.demo_daytrade`, log `daytrade_results.log`; 6 coins, 1h, Jan 2024–Nov 2026, 60/40 split):
every strategy loses after realistic costs (0.07%/side). Gross edge is ~0 or unstable (momentum was -10%/yr gross overall but +40%/yr OOS at zero cost: regime-dependent),
and 2–4 trades/day costs 100–200%/yr. Only Donchian breakout (0.3 trades/day) was ~flat (-1.6%/yr at retail fees, +7.5%/yr at 0.03%/side), not significant.
**Caveat:** ~8 strategies x 6 coins tested; any positive cell could be chance.
