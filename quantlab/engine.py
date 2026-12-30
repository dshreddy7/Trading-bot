"""Pure-Python, long-only, single-asset paper trading reference implementation.

The strategy sees completed bar closes; proposals are considered at the next
bar's open. All fills are simulated. There is no network or broker integration.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_DOWN
from enum import Enum
from typing import Iterable, Protocol

D = Decimal
ZERO = D("0")
ONE = D("1")
UNIT = D("0.000001")


class Action(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True)
class Bar:
    timestamp: str
    open: Decimal
    close: Decimal

    def __post_init__(self) -> None:
        if not self.timestamp or any(not p.is_finite() or p <= ZERO for p in (self.open, self.close)):
            raise ValueError("Bar timestamp and finite positive prices required")


@dataclass(frozen=True)
class Proposal:
    action: Action
    reason: str


class Strategy(Protocol):
    def propose(self, closes: tuple[Decimal, ...], quantity: Decimal) -> Proposal: ...


@dataclass(frozen=True)
class MovingAverageAgent:
    fast: int = 3
    slow: int = 6

    def __post_init__(self) -> None:
        if not 1 <= self.fast < self.slow:
            raise ValueError("Require 1 <= fast < slow")

    def propose(self, closes: tuple[Decimal, ...], quantity: Decimal) -> Proposal:
        if len(closes) < self.slow:
            return Proposal(Action.HOLD, "insufficient completed bars")
        fast = sum(closes[-self.fast:]) / self.fast
        slow = sum(closes[-self.slow:]) / self.slow
        if fast > slow and quantity == ZERO:
            return Proposal(Action.BUY, "fast mean above slow mean")
        if fast < slow and quantity > ZERO:
            return Proposal(Action.SELL, "fast mean below slow mean")
        return Proposal(Action.HOLD, "no position change")


@dataclass(frozen=True)
class RiskPolicy:
    max_allocation: Decimal = D("0.20")
    max_drawdown: Decimal = D("0.10")
    fee_bps: Decimal = D("5")
    slippage_bps: Decimal = D("10")

    def __post_init__(self) -> None:
        if any(not x.is_finite() for x in (self.max_allocation, self.max_drawdown,
                                               self.fee_bps, self.slippage_bps)):
            raise ValueError("Risk parameters must be finite")
        if not (ZERO < self.max_allocation <= ONE and ZERO < self.max_drawdown < ONE):
            raise ValueError("Allocation and drawdown must be valid fractions")
        if not (ZERO <= self.fee_bps < D("10000") and ZERO <= self.slippage_bps < D("10000")):
            raise ValueError("Fees and slippage must be in [0, 10000) bps")


@dataclass
class Portfolio:
    cash: Decimal
    quantity: Decimal = ZERO

    def equity(self, price: Decimal) -> Decimal:
        return self.cash + self.quantity * price


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    quantity: Decimal
    reason: str


class RiskAgent:
    """Independent deterministic gate. It can forbid entries, never bypass them."""

    def __init__(self, policy: RiskPolicy):
        self.policy = policy

    def review(self, proposal: Proposal, portfolio: Portfolio, fill_price: Decimal,
               mark_price: Decimal, halted: bool) -> RiskDecision:
        if proposal.action == Action.HOLD:
            return RiskDecision(False, ZERO, "no order")
        if proposal.action == Action.SELL:
            return RiskDecision(portfolio.quantity > ZERO, portfolio.quantity, "exit only")
        if proposal.action != Action.BUY:
            return RiskDecision(False, ZERO, "unsupported action")
        if halted:
            return RiskDecision(False, ZERO, "drawdown gate: entries halted")
        fee = self.policy.fee_bps / D("10000")
        equity = portfolio.equity(mark_price)
        if equity <= ZERO:
            return RiskDecision(False, ZERO, "nonpositive equity")
        # Solve allocation after execution costs:
        # (existing marked notional + q*mark) <= allocation*(equity - q*cost_drag).
        cost_per_unit = fill_price * (ONE + fee)
        drag = cost_per_unit - mark_price
        room = self.policy.max_allocation * equity - portfolio.quantity * mark_price
        q_cap = room / (mark_price + self.policy.max_allocation * drag)
        q_cash = portfolio.cash / cost_per_unit
        quantity = max(ZERO, min(q_cash, q_cap)).quantize(UNIT, rounding=ROUND_DOWN)
        return RiskDecision(quantity > ZERO, quantity, "allocation and cash constrained")


class PaperExecutionAgent:
    """Applies adverse slippage and fees; never contacts an exchange."""

    def __init__(self, policy: RiskPolicy):
        self.policy = policy

    def price(self, action: Action, open_price: Decimal) -> Decimal:
        slip = self.policy.slippage_bps / D("10000")
        return open_price * (ONE + slip if action == Action.BUY else ONE - slip)

    def fill(self, portfolio: Portfolio, action: Action, quantity: Decimal,
             price: Decimal) -> Decimal:
        if quantity <= ZERO or price <= ZERO:
            raise ValueError("positive quantity and price required")
        gross = quantity * price
        fee = gross * self.policy.fee_bps / D("10000")
        if action == Action.BUY:
            if gross + fee > portfolio.cash:
                raise ValueError("insufficient simulated cash")
            portfolio.cash -= gross + fee
            portfolio.quantity += quantity
        elif action == Action.SELL:
            if quantity > portfolio.quantity:
                raise ValueError("oversell not allowed")
            portfolio.cash += gross - fee
            portfolio.quantity -= quantity
        else:
            raise ValueError("HOLD cannot fill")
        return fee


@dataclass(frozen=True)
class RunResult:
    summary: dict
    events: list[dict]


def run_backtest(bars: Iterable[Bar], strategy: Strategy, policy: RiskPolicy,
                 initial_cash: Decimal = D("10000")) -> RunResult:
    """Review each pending proposal at the next open; log decisions and marks."""
    if not initial_cash.is_finite() or initial_cash <= ZERO:
        raise ValueError("initial cash must be finite and positive")
    market = list(bars)
    if not market:
        raise ValueError("at least one bar required")
    if any(a.timestamp >= b.timestamp for a, b in zip(market, market[1:])):
        raise ValueError("bar timestamps must strictly increase")
    portfolio = Portfolio(initial_cash)
    risk = RiskAgent(policy)
    execution = PaperExecutionAgent(policy)
    history: list[Decimal] = []
    events: list[dict] = []
    peak = initial_cash
    max_dd = ZERO
    halted = False
    pending: Proposal | None = None
    origin: str | None = None
    fees = ZERO
    trades = 0

    def emit(kind: str, timestamp: str, **fields: object) -> None:
        events.append({"seq": len(events) + 1, "type": kind, "timestamp": timestamp, **fields})

    def mark(price: Decimal, timestamp: str, phase: str) -> None:
        nonlocal peak, max_dd, halted
        equity = portfolio.equity(price)
        peak = max(peak, equity)
        drawdown = (peak - equity) / peak
        max_dd = max(drawdown, max_dd)
        if drawdown >= policy.max_drawdown and not halted:
            halted = True
            emit("risk_halt", timestamp, phase=phase, drawdown=drawdown)
        emit("mark", timestamp, phase=phase, equity=equity, drawdown=drawdown,
             cash=portfolio.cash, quantity=portfolio.quantity)

    for bar in market:
        mark(bar.open, bar.timestamp, "open")
        # Sticky halt: flatten at the next executable open; no future entries.
        if halted and portfolio.quantity > ZERO:
            pending = Proposal(Action.SELL, "drawdown halt: flatten")
            origin = None
        if pending is not None and pending.action != Action.HOLD:
            price = execution.price(pending.action, bar.open)
            decision = risk.review(pending, portfolio, price, bar.open, halted)
            emit("risk_decision", bar.timestamp, action=pending.action.value,
                 proposal_timestamp=origin, proposal_reason=pending.reason, **asdict(decision))
            if decision.approved:
                fee = execution.fill(portfolio, pending.action, decision.quantity, price)
                fees += fee
                trades += 1
                emit("paper_fill", bar.timestamp, action=pending.action.value,
                     quantity=decision.quantity, price=price, fee=fee,
                     proposal_timestamp=origin)
        mark(bar.close, bar.timestamp, "close")
        history.append(bar.close)
        pending = strategy.propose(tuple(history), portfolio.quantity)
        origin = bar.timestamp
        emit("proposal", bar.timestamp, action=pending.action.value, reason=pending.reason)
    if pending and pending.action != Action.HOLD:
        emit("expired", market[-1].timestamp, action=pending.action.value,
             reason="no subsequent open")
    equity = portfolio.equity(market[-1].close)
    return RunResult(
        summary={"initial_cash": initial_cash, "final_equity": equity,
                 "net_return_pct": (equity / initial_cash - ONE) * 100,
                 "max_drawdown_pct": max_dd * 100, "paper_fills": trades,
                 "total_fees": fees, "open_quantity": portfolio.quantity,
                 "risk_halted": halted, "bars": len(market), "mode": "simulation_only"},
        events=events,
    )
