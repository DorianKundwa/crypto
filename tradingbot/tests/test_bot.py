import time, unittest
from tradingbot.config import Config
from tradingbot.sentiment import score_headline
from tradingbot.news import NewsStore, NewsItem
from tradingbot.paper import vetoed
from tradingbot.strategy import CarryStrategy, breakeven_intervals
from tradingbot.risk import RiskEngine
from tradingbot import backtest

class T(unittest.TestCase):
    def test_sentiment(self):
        s = score_headline("Hackers drained $50M from Solana bridge")
        self.assertEqual((s.event, s.coins), ("hack", ("SOL",)))
        self.assertEqual(score_headline("Bitcoin ETF approval expected").event, "etf")
    def test_dedupe_and_veto(self):
        st, now = NewsStore(), time.time()
        it = NewsItem(now, "x", "ETH exploit drains protocol")
        s = score_headline(it.title)
        self.assertTrue(st.add(it, s.score, s.event, s.coins))
        self.assertFalse(st.add(it, s.score, s.event, s.coins))
        self.assertTrue(vetoed(st, "ETH", now)); self.assertFalse(vetoed(st, "BTC", now))
    def test_strategy(self):
        s = CarryStrategy(Config())
        self.assertEqual(s.decide(0.0003, False, False), "open")
        self.assertEqual(s.decide(0.0003, False, True), "hold")
        self.assertEqual(s.decide(0.0003, True, True), "close")
        self.assertEqual(s.decide(0.00001, True, False), "close")
    def test_breakeven(self):
        self.assertAlmostEqual(breakeven_intervals(Config(), 0.0001), 28.0)  # 4*(0.0007)/0.0001
    def test_risk_kill_switch(self):
        r = RiskEngine(Config(), 1000); r.update(850); self.assertTrue(r.halted)
        self.assertEqual(r.allowed_notional(850, 0), 0.0)
    def test_backtest_runs_and_veto_reduces_exposure(self):
        rows = backtest.synthetic_funding()
        a = backtest.run(rows)
        b = backtest.run(rows, veto_fn=lambda c, ts: True)
        self.assertEqual(b.trades, 0); self.assertEqual(b.final_equity, 10_000.0)
        self.assertGreater(len(a.curve), 0)
if __name__ == "__main__": unittest.main()
