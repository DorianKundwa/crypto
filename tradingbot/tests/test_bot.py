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

class VetoRules(unittest.TestCase):
    def test_untagged_headline_never_vetoes(self):
        st, now = NewsStore(), time.time(); it = NewsItem(now, "x", "AI hackers exploit Microsoft flaw")
        s = score_headline(it.title); st.add(it, s.score, s.event, s.coins)
        self.assertEqual(s.event, "hack"); self.assertFalse(vetoed(st, "BTC", now))

class PaperRun(unittest.TestCase):
    def test_step_trend_and_idempotent_and_killswitch(self):
        from tradingbot import paper_run as pr
        up = [(i, 100 + i) for i in range(250)]; down = [(i, 400 - i) for i in range(250)]
        closes = {c: up for c in pr.COINS}
        st, msg = pr.step({"cash": 1000.0, "qty": {}}, closes, "d1")
        self.assertGreater(sum(st["qty"].values()), 0); self.assertAlmostEqual(st["cash"] + sum(q * 349 for q in st["qty"].values()), 1000 - 0.001 * 1000, delta=2)
        st2, msg2 = pr.step(st, closes, "d1"); self.assertEqual(msg2, "already ran today")
        st3, _ = pr.step({"cash": 1000.0, "qty": {}}, {c: down for c in pr.COINS}, "d1"); self.assertEqual(st3["qty"], {})
        st4 = {"cash": 100.0, "qty": {"BTCUSDT": 1.0}, "peak": 1000.0}      # equity ~ 100+349 -> deep drawdown -> flat
        st4, _ = pr.step(st4, closes, "d2"); self.assertAlmostEqual(st4["qty"]["BTCUSDT"] * 349, 0, delta=1)

class SmartMoney(unittest.TestCase):
    def test_aggregate_and_pick(self):
        from tradingbot import smartmoney as sm
        agg = sm.aggregate([{"assetPositions": [{"position": {"coin": "BTC", "szi": "1", "positionValue": "100"}}, {"position": {"coin": "ETH", "szi": "-2", "positionValue": "50"}}]},
                            {"assetPositions": [{"position": {"coin": "BTC", "szi": "-1", "positionValue": "30"}}, {"position": {"coin": "ETH", "szi": "0", "positionValue": "0"}}]}])
        self.assertEqual(agg["BTC"], (70.0, 100.0, 30.0, 2)); self.assertEqual(agg["ETH"][0], -50.0)
        mk = lambda a, av, allp, mp: {"ethAddress": a, "accountValue": str(av), "windowPerformances": [["month", {"pnl": str(mp), "roi": "0.1", "vlm": "1000000"}], ["allTime", {"pnl": str(allp), "roi": "0.5", "vlm": "5000000"}]]}
        rows = [mk("a", 1e6, 500, 100), mk("b", 1e6, 200, 190), mk("c", 1e3, 900, 0)]     # c too small; prior(a)=400, prior(b)=10
        self.assertEqual(sm.pick_wallets(rows, top=5), ["a", "b"])

class FakeClient:
    def __init__(self, text): self.t = text; self.messages = self
    def create(self, **kw):
        assert "<headline>" in kw["messages"][0]["content"]
        class R: pass
        r = R(); c = R(); c.text = self.t; r.content = [c]; return r

class AI(unittest.TestCase):
    def test_parse_and_clip(self):
        from tradingbot.ai_sentiment import ClaudeScorer
        s = ClaudeScorer(FakeClient('ok {"event":"hack","coins":["SOL","FAKE"],"score":-5,"confidence":0.9}'))("x")
        self.assertEqual((s.event, s.coins, s.score), ("hack", ("SOL",), -1.0))
    def test_low_confidence_neutralised_and_bad_event(self):
        from tradingbot.ai_sentiment import ClaudeScorer
        s = ClaudeScorer(FakeClient('{"event":"buy_everything","coins":[],"score":-1,"confidence":0.2}'))("x")
        self.assertEqual((s.event, s.score), (None, 0.0))
    def test_fallback_on_garbage(self):
        from tradingbot.ai_sentiment import ClaudeScorer
        s = ClaudeScorer(FakeClient("not json"))("Solana bridge hacked")
        self.assertEqual(s.event, "hack")
    def test_no_key_uses_rules(self):
        import os; os.environ.pop("ANTHROPIC_API_KEY", None)
        from tradingbot.ai_sentiment import ClaudeScorer
        self.assertEqual(ClaudeScorer()("Binance will delist XYZ").event, "delisting")

if __name__ == "__main__": unittest.main()
