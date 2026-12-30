import unittest
from decimal import Decimal as D
from quantlab.engine import (Action, Bar, MovingAverageAgent, PaperExecutionAgent,
                             Portfolio, Proposal, RiskAgent, RiskPolicy, run_backtest)


class BuyAgent:
    def propose(self, closes, quantity):
        return Proposal(Action.BUY, "test buy")


def bars(*prices):
    return [Bar(f"2020-01-{i+1:02}", D(str(o)), D(str(c))) for i, (o,c) in enumerate(prices)]


class EngineTests(unittest.TestCase):
    def test_next_open_no_lookahead(self):
        result = run_backtest(bars((100, 110), (120, 130)), BuyAgent(), RiskPolicy())
        fill = next(e for e in result.events if e["type"] == "paper_fill")
        self.assertEqual(fill["timestamp"], "2020-01-02")
        self.assertEqual(fill["proposal_timestamp"], "2020-01-01")
        self.assertEqual(fill["price"], D("120.120"))

    def test_last_proposal_expires(self):
        result = run_backtest(bars((100,100)), BuyAgent(), RiskPolicy())
        self.assertEqual(result.summary["paper_fills"], 0)
        self.assertEqual(result.events[-1]["type"], "expired")

    def test_allocation_after_fees_and_slippage(self):
        p = Portfolio(D("10000"))
        policy = RiskPolicy()
        exe = PaperExecutionAgent(policy)
        price = exe.price(Action.BUY, D("100"))
        decision = RiskAgent(policy).review(Proposal(Action.BUY,"test"), p, price,D("100"),False)
        self.assertTrue(decision.approved)
        exe.fill(p,Action.BUY,decision.quantity,price)
        self.assertLessEqual(p.quantity*100 / p.equity(D("100")), policy.max_allocation)
        self.assertGreaterEqual(p.cash, 0)

    def test_halt_blocks_entries(self):
        d = RiskAgent(RiskPolicy()).review(Proposal(Action.BUY,"test"),Portfolio(D("1000")),
                                          D("100"),D("100"),True)
        self.assertFalse(d.approved)

    def test_halt_flattens_and_stays_halted(self):
        policy = RiskPolicy(max_allocation=D("0.90"),max_drawdown=D("0.10"))
        result = run_backtest(bars((100,100),(100,60),(55,55),(60,100),(100,110)),
                              BuyAgent(),policy)
        self.assertTrue(result.summary["risk_halted"])
        self.assertEqual(result.summary["open_quantity"], 0)
        fills = [e for e in result.events if e["type"]=="paper_fill"]
        self.assertEqual([e["action"] for e in fills], ["BUY","SELL"])
        self.assertTrue(any(e["type"]=="risk_decision" and not e["approved"]
                            for e in result.events))

    def test_exit_allowed_when_halted(self):
        d = RiskAgent(RiskPolicy()).review(Proposal(Action.SELL,"test"),
                Portfolio(D("10"),D("2")),D("100"),D("100"),True)
        self.assertTrue(d.approved)
        self.assertEqual(d.quantity,D("2"))

    def test_duplicate_bars_rejected(self):
        b = Bar("2020-01-01",D("100"),D("100"))
        with self.assertRaises(ValueError):
            run_backtest([b,b],BuyAgent(),RiskPolicy())

    def test_invalid_values_rejected(self):
        for invalid in [D("0"),D("-1"),D("NaN"),D("Infinity")]:
            with self.assertRaises(ValueError):
                Bar("2020-01-01",invalid,D("100"))
        with self.assertRaises(ValueError):
            RiskPolicy(max_allocation=D("1.01"))

    def test_ma_warmup(self):
        p = MovingAverageAgent().propose((D("100"),),D("0"))
        self.assertEqual(p.action,Action.HOLD)

    def test_oversell_rejected(self):
        with self.assertRaises(ValueError):
            PaperExecutionAgent(RiskPolicy()).fill(Portfolio(D("100")),Action.SELL,D("1"),D("100"))

    def test_replay_deterministic(self):
        data = bars((100,100),(100,101),(101,102))
        self.assertEqual(run_backtest(data,BuyAgent(),RiskPolicy()),
                         run_backtest(data,BuyAgent(),RiskPolicy()))

    def test_fee_and_slippage_are_adverse(self):
        p = Portfolio(D("1000"))
        ex = PaperExecutionAgent(RiskPolicy())
        buy_price = ex.price(Action.BUY,D("100"))
        sell_price = ex.price(Action.SELL,D("100"))
        ex.fill(p,Action.BUY,D("1"),buy_price)
        ex.fill(p,Action.SELL,D("1"),sell_price)
        self.assertLess(p.cash,D("1000"))
        self.assertEqual(p.quantity,0)

if __name__ == "__main__":
    unittest.main()
