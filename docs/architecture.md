# Architecture decisions and evaluation plan

## Decision record

| Decision | Rationale | Trade-off |
| --- | --- | --- |
| Deterministic agents | A baseline must be repeatable and inspectable before introducing LLMs. | No natural-language strategy development yet. |
| Proposal → decision → execution | Separate responsibilities; risk has its own veto. | Sequential replay rather than distributed orchestration. |
| Next-open fills | Proposals use only completed closes. | Simplifies exchange mechanics and does not model latency. |
| Decimal monetary arithmetic | Makes cost calculations and policy tests explicit. | Slower than vectorized floating-point analysis. |
| Local CSV replay | Reproducible and independent of credentials. | No real-time or point-in-time data service. |
| JSON Lines audit | Easy to parse and correlate by event sequence. | Local files are not immutable or tamper-evident. |

## Contracts and ownership

| Component | Inputs | Outputs | Authority |
| --- | --- | --- | --- |
| Strategy | Completed close history, quantity | BUY / SELL / HOLD, reason | Propose only |
| Replay orchestrator | Sequential bars and portfolio state | Next-open review, events | Own event ordering |
| Risk gate | Proposal, current cash and positions, modeled fill and mark prices, halt state | Decision and permitted quantity | Approve, resize or reject |
| Paper execution | Approved quantity and synthetic fill price | Updated cash/quantity, fee | Simulated fills only |
| Evaluation | Marks and fills | Return, observed drawdown, cost, fill count | Read only |

Risk gates are deterministic and independent of strategy code. A future language model must not be allowed to mutate holdings, relax controls, or call a broker.

## Event sequence

1. Mark the opening price and update the observed equity peak/drawdown.
2. If a sticky risk halt applies and a position is open, create an exit proposal.
3. Review the previous actionable proposal against opening prices, cash, fees, slippage and allocation limits.
4. Simulate any approved fill. Emit approval/rejection and fill events.
5. Mark the closing price; evaluate drawdown. Make the closing price available to the strategy.
6. Record the next strategy proposal. At the final bar, expire a non-HOLD proposal that has no next open.

## Evaluation matrix

| Requirement | Evidence in v0.1 |
| --- | --- |
| No same-bar look-ahead fill | Next-open execution test |
| Cash and exposure controls | Post-cost allocation and nonnegative cash test |
| Exit while risk-halted | Gate and sticky-halt replay tests |
| Conservative synthetic transaction costs | Adverse fill prices and round-trip fee test |
| Deterministic reproduction | Same run equals repeated run |
| Input validation | Invalid prices and duplicate timestamps tests |
| Audit completeness | Fill count, sequential event IDs and summary integration test |

Additional evaluation before considering any external financial integration: point-in-time market data, out-of-sample and walk-forward tests, benchmarks, scenario and gap tests, latency/volume/partial-fill models, reconciliation, security review, and human governance. None of those production capabilities is claimed here.

## Future agent interoperability

A prospective research-plane design could expose read-only data and simulation tools through Model Context Protocol (MCP), while Agent-to-Agent (A2A) interfaces coordinate research tasks between bounded agents. The data adapter would return a timestamp, source identity, schema version, and completeness flags. The orchestrator would validate typed messages, enforce deadlines and retain trace IDs. The execution plane would remain inaccessible to language models. These are architectural proposals, not implemented protocols.

## Known limitations

- Single asset, long-only, fractional simulated positions, fixed fee and slippage assumptions.
- A target allocation controls **new entries**; market moves may increase actual exposure afterward.
- Open/close marks omit intrabar price movements. Drawdown can exceed the threshold before liquidation, especially after a price gap or at the last bar. An open position on the final bar remains marked to market.
- The demonstration uses a simple moving-average signal and synthetic calendar dates, not empirical evidence of strategy quality.
- No order books, liquidity, market-impact model, leverage, shorts, real broker, exchange calendars or asset corporate actions.
- No production permissions, cryptographic audit integrity, authentication, or financial compliance certification.
