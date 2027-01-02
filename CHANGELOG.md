# Changelog

## Hosted edition (Strategy Chat)

- Sync the deployed Worker dashboard into the repository.
- Connect real Alpaca historical data from the private session.
- Generate, validate and revise custom trading rules with local parsing or optional OpenAI API.
- Dependency-free local Node.js adapter, test suite and CI.

## 0.2.0

- Local interactive dashboard, read-only Alpaca historical data/catalog and CSV import.
- Three strategy types, benchmark and drawdown charts, manual simulated account.
- Optional OpenAI research review and offline statistical fallback.
- API integration tests with simulated provider responses.

## 0.1.0

- Initial offline research harness with separated strategy, risk and paper execution.
- Causal next-open replay, allocation limits and sticky drawdown halt.
- Synthetic example, JSONL audit output, CLI, tests and CI workflow.
- Architecture decision record and selection guide.
- Credited reference snapshot of Viprasol Tech's Awesome Trading Bots.

This is a new simulation harness, not a release of the upstream project.

## News sentiment watchlist

- Editable 9-symbol default watchlist (up to 20), real Alpaca news polling, source evidence and five research labels.
- Optional OpenAI sentiment assessment, conservative strong-score evidence gating, local heuristic fallback, and stale-feed handling.
- Added endpoint regression tests and documentation.

## Sentiment paper trading and MCP

- Five-level signal execution in a separate simulated cash-only portfolio, with position and budget limits, current quote checks, and duplicate-fingerprint prevention.
- Read-only MCP signal report and policy tools, private per-user snapshot, copy and email draft sharing.
- Added paper simulation and MCP isolation/staleness tests.
