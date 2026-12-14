# tradingbot — funding carry + news veto (paper only)

Run tests: `python3 -m unittest tradingbot.tests.test_bot -v`

## How it works
1. **News**: RSS/APIs -> `NewsStore` (SQLite, our own first-seen timestamp, deduped) -> `sentiment.score_headline` -> event/coins/score.
2. **Strategy**: long spot + short perp (delta-neutral) when funding >= entry threshold; exit when funding decays or a tail-risk event (hack/depeg/delisting/regulatory) hits that coin.
3. **Risk**: per-coin and total exposure caps, drawdown kill switch. `paper_only=True`; no live order code exists.
4. **Backtest**: funding PnL minus 4 fills of fee+slippage per round trip.

## Real-data results (Binance archive, 2024-01 -> 2026-11, 6 coins)
Fetch: `python3 -m tradingbot.data` (data.binance.vision static files; the futures API returns 451 from cloud IPs).
Demos: `python3 -m tradingbot.demo_real`. AI scorer: `tradingbot/ai_sentiment.py` (needs `ANTHROPIC_API_KEY`; untested live).

| Finding | Number |
|---|---|
| Mean funding, annualized | 13.2% (24H1) -> 7.9% -> 1.6% -> 3.8% -> -0.2% -> 4.6% (26H2) |
| Default carry, full period | +3.76% total (~1.3%/yr), max DD 1.4%, costs ate 278 of 616 funding |
| Best in-sample params | +5% in-sample, **-0.26% out-of-sample** (edge gone: funding < entry threshold) |
| Lower fees (maker) | +5.4% total — fees matter as much as signals |
| Price-shock veto proxy | -1.0% (churn raised costs) — a naive veto hurts |
| BTC buy&hold, same period | +37.7% (far larger drawdowns) |

**Conclusion:** classic funding carry on majors has largely decayed since 2024 and is not a profit engine by itself.
No historical news exists, so the news veto is *unvalidated*; start logging now.

## Where profit could come from (honest ranking)
- **Carry itself**: funding premia on perps are real but shrinking as markets mature; costs eat most small spreads (breakeven at 0.01%/8h funding is 28 intervals ≈ 9 days with default costs).
- **News as loss avoidance, not alpha**: the veto's value is avoiding tail events (exchange hack, depeg, delisting) that wipe out months of carry. Measure it by max-drawdown reduction, not return.
- **Selectivity**: trade only when funding is far above breakeven; rank coins by funding / liquidity; cut when funding decays.
- **Fee tier**: maker fees / VIP tiers change breakeven dramatically.

## What kills it
Liquidation of the short-perp leg in a squeeze (needs low leverage + margin buffer), exchange counterparty risk, funding flipping negative, basis moves, crowding. None of the margin/basis effects are modeled yet.

## Validation roadmap (before any capital)
1. Replace synthetic data with real historical funding + prices (needs an exchange host the network allows or a CSV import).
2. Model basis PnL and margin/liquidation; walk-forward test thresholds.
3. Log live news for weeks; measure whether veto events actually preceded drawdowns.
4. Paper trade on exchange testnet; only then tiny real size.
