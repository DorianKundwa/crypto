# Signals and data sources

| Signal | Source | Notes |
|---|---|---|
| Price/OHLCV/order book | Exchange WebSockets via ccxt | Free, fast |
| Funding rate, OI, liquidations | [CoinGlass API v4](https://docs.coinglass.com/) (`open-api-v4.coinglass.com`) | Free-tier terms conflict across sources (30 req/min Hobbyist vs 10k calls/mo, no history) — check pricing page |
| Liquidation stream | CoinGlass WebSocket `liquidationOrders` | Verified in docs snippet |
| News headlines | [Benzinga Crypto News API](https://www.benzinga.com/apis/cloud-product/crypto-news-api) (REST/WS/webhook, paid, ~30–60 headlines/day) | Verified |
| Market WS comparison | [CoinMarketCap article](https://coinmarketcap.com/api/bg/resources/crypto-websocket-apis-compared-latency-limits-and-reconnects/) | Findings not seen |
| Exchange announcements, RSS (CoinDesk, The Block), X/Telegram | Direct | Unverified; test latency |
| CryptoPanic, Tree of Alpha | — | Not verified; needs search |
| On-chain (Glassnode etc.) | — | Not verified; Studio reportedly free→$999/mo (competitor claim) |

Practitioner rule: combine funding with OI, liquidations and price action; funding alone doesn't predict reversals.
