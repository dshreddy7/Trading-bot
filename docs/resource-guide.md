# Framework selection guide

The [credited upstream resource directory](../resources/upstream/README.md) is a starting point for discovering libraries. The following is a selection framework, not an independent review of the linked projects. Check current project documentation, maintenance, license, and data rights before choosing one.

| Research need | Candidates from the upstream list | Evaluation |
| --- | --- | --- |
| Historical backtesting | Backtrader, vectorbt, backtesting.py | Point-in-time semantics, fill and cost models |
| Multi-asset engine | LEAN, Nautilus Trader | Replay/live parity, order lifecycle, clocks |
| ML research | Qlib, FinRL | Split methodology, leakage, reproducibility |
| Data access | yfinance, Databento, CCXT | Licensing, coverage, timestamp quality, failure modes |
| Portfolio analytics | QuantStats, PyPortfolioOpt | Benchmark definitions, missing samples, constraints |
| Broker integration (future) | alpaca-py, CCXT | Paper environments, order reconciliation, restricted credentials |

### Adoption checklist

1. Reproduce a documented result locally, including data provenance and pinned environment.
2. Compare on identical inputs, costs and benchmarks rather than claimed returns.
3. Test gaps, invalid inputs, API failures and duplicated events.
4. Keep secrets outside source control; use read-only data access during research.
5. Document deployment controls, operational support, risk ownership and licensing.

The current harness does **not** depend on or integrate these projects.
