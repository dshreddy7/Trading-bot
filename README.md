# Agentic Quant Lab

**Risk-first, auditable architecture for systematic trading research.**

A small Python reference implementation for experimenting with separated strategy, risk, and execution responsibilities. The objective is not to claim alpha, but to demonstrate how a trading research workflow can be reproducible, governed, and evaluated before integrating any real infrastructure.

**v0.2 · Python 3.11+ · No runtime dependencies · Simulation only**

## Hosted edition with Strategy Chat

The latest private web-dashboard source is included in [hosted/](hosted/README.md). It includes the real-data connection form, browser-session paper account, configurable strategy chat, custom rule validation and backtesting. This is the same Worker implementation deployed to the private Site; the Python edition below remains available as an independent reference harness.

Run the latest edition directly from a local or Codex checkout (Node.js 20+):

```bash
cd hosted
npm test
npm run dev
```

Open http://127.0.0.1:8765. Do not commit API credentials.

## Interactive dashboard

Start the local visual research terminal:

```bash
python3 -m quantlab.dashboard
```

Open **http://127.0.0.1:8765**. No credentials are needed for the explicitly labeled synthetic demo or user-imported CSV. Configure any ticker, historical dates, one of three strategies (moving averages, momentum, mean reversion), starting capital, allocation, observed drawdown halt, fees and slippage. Explore equity versus a simple buy-and-hold benchmark, price and drawdown charts; inspect fills and export the complete JSONL audit. Each backtest starts a separate in-memory manual paper account using its last historical close. Reset it at any time; this is not a live brokerage account.

### Real historical data and AI

Get your own Alpaca paper-environment API credentials from [Alpaca](https://alpaca.markets/) and set these **locally** before launching. Do not commit keys or share them in issues.

```bash
export APCA_API_KEY_ID="your-alpaca-key"
export APCA_API_SECRET_KEY="your-alpaca-secret"
# Optional: use a data feed your plan supports (default iex).
export ALPACA_FEED="iex"
# Optional: AI analysis (usage may incur API charges).
export OPENAI_API_KEY="your-openai-api-key"
export OPENAI_MODEL="gpt-4.1-mini"
python3 -m quantlab.dashboard
```

Select **Alpaca historical data** to request genuine split-adjusted daily bars. The searchable [Alpaca asset catalog](https://docs.alpaca.markets/us/reference/get-v2-assets-1) covers active US equity assets supported by that provider, not an authoritative Robinhood listing. Manual ticker input and historical CSV import broaden coverage. Robinhood supports additional security types and selected OTC/foreign listings; actual data availability varies with feed, coverage and entitlement. See the [historical bars API](https://docs.alpaca.markets/us/reference/stockbars).

With an OpenAI key, **Analyze results** sends only the simulated summary, symbol, source and strategy to the Responses API (with storage disabled in the request); it does not send account credentials or execute trades. Without a key it generates a clearly labeled deterministic local analysis. The data and AI provider integrations are tested with simulated API responses; live authentication requires user credentials and an internet connection.

**Operational scope:** local-only single-user prototype. Daily historical bars are not real-time quotes. Paper balances reset on a new replay/server restart; manual orders use the displayed historical close with configured fee/slippage and enforce cash, holding and allocation limits. The backtest's sticky drawdown halt applies to automated replay, not the standalone static manual practice account. No orders are ever sent to Alpaca or Robinhood.

## Architecture

```mermaid
flowchart LR
    D["Historical CSV"] --> S["Strategy agent"]
    S -->|"Typed proposal"| O["Replay orchestrator"]
    O -->|"Next bar open"| R["Independent risk gate"]
    R -->|Approved| P["Paper execution"]
    R -->|Denied| A["Audit log"]
    P --> M["Portfolio state"]
    M --> O
    S --> A
    P --> A
    M --> A
    A --> E["Evaluation summary"]
```

The agents here are deterministic, typed Python components—not LLM agents or autonomous financial advisers. Their boundaries are designed for future experimentation with provider-neutral adapters, while preserving the independent risk gate.

## Quick start

Clone or extract the repository, then run from its root:

```bash
python -m quantlab --data examples/synthetic_bars.csv
python -m unittest discover -s tests -v
```

Optional custom run:

```bash
python -m quantlab --data examples/synthetic_bars.csv \
  --out runs/experiment-01 --initial-cash 10000 \
  --fast 3 --slow 6 --max-allocation 0.20 \
  --max-drawdown 0.10 --fee-bps 5 --slippage-bps 10
```

Output:

- `runs/demo/summary.json` — ending equity, return, maximum observed drawdown, fill count, fees and open quantity.
- `runs/demo/audit.jsonl` — sequenced proposals, decisions, simulated fills, marks and risk-halt events. Monetary values are serialized as decimal strings.

### Reproducible demo

Measured locally using the included **synthetic**, 30-bar CSV and default settings:

| Metric | Simulated result |
| --- | ---: |
| Starting cash | 10,000.00 |
| Ending equity | 9,950.57 |
| Net return | −0.49% |
| Maximum observed drawdown | 1.70% |
| Simulated fills | 4 |
| Fees | 3.98 |

This deliberately modest example illustrates accounting and controls, not investment performance or a recommendation. See [architecture and limitations](docs/architecture.md) for the assumptions.

## What this implementation demonstrates

- **Causal replay**: a proposal generated from completed closes can fill only at a subsequent open. Unexecuted final-bar proposals expire.
- **Independent decision gate**: order sizing is constrained by cash and target exposure after modeled fees and adverse slippage.
- **Sticky risk halt**: observed drawdown triggers a halt for new entries; any existing position is scheduled for liquidation at the next modeled executable open.
- **Execution boundary**: no broker SDK, API keys, live data or real order submission.
- **Auditability**: every non-hold proposal, gate decision, fill, portfolio mark and halt can be inspected in the append-ordered event stream (which also records holds).
- **Testability**: standard-library tests cover replay, constraints, accounting, CSV input and audit output.

## Repository map

| Path | Purpose |
| --- | --- |
| `quantlab/engine.py` | Agent/component contracts, risk gate, paper engine and deterministic replay |
| `quantlab/cli.py` | CLI and CSV ingestion |
| `tests/` | Unit and integration tests |
| `examples/` | Synthetic, offline example |
| `docs/architecture.md` | Architecture decisions and evaluation plan |
| `docs/resource-guide.md` | Framework selection guide |
| `resources/upstream/` | Original curated reference snapshot, with its own attribution |

## Roadmap

- [x] Typed strategy, risk and execution interfaces
- [x] Offline risk-first orchestration and structured audit logs
- [x] Deterministic replay tests and synthetic example
- [ ] Event-based replay with multiple assets, partial fills and trading calendars
- [ ] Benchmark and walk-forward experiment harness
- [ ] Read-only market-data adapters and provenance controls
- [ ] LLM-assisted research with evaluation and tool permission boundaries
- [ ] MCP/A2A interoperability prototypes (explicitly separated from execution)

## Provenance and license

The executable research harness and new architecture documentation were prepared with AI assistance for Sreeharsha Reddy Devalla's portfolio project. The inherited curated resource list comes from [Viprasol Tech's Awesome Trading Bots](https://github.com/Viprasol-Tech/awesome-trading-bots), copyright 2025 Viprasol Tech Private Limited, under the MIT license. An unchanged snapshot is retained in [resources/upstream](resources/upstream/README.md), including its original license, logo and authorship. The snapshot is a reference, not a claim of authorship or endorsement. External project links and capabilities are inherited and have not been independently re-verified.

This distribution includes the [MIT license](LICENSE). Each referenced third-party project has its own licensing and terms.

## Disclaimer

Educational software for offline simulations only. It does not execute real trades, provide investment advice, guarantee risk limits, or forecast performance. Real trading can involve substantial losses, gaps, slippage, fees, and operational failures. The included data is entirely synthetic.

### Hosted news sentiment watchlist

The hosted edition now monitors configurable ticker-specific Alpaca news approximately every minute in an active browser tab, with five research labels, optional OpenAI sentiment classification, source links and stale-data handling. See [hosted documentation](hosted/README.md#news-sentiment-watchlist) for setup and limitations. No trade orders are generated from news.

### Automated sentiment paper trading and MCP

The hosted dashboard includes a separate opt-in simulated portfolio, using actual Alpaca bid/ask quotes during the regular market session, and a read-only Site MCP for the latest private sentiment report. See [hosted documentation](hosted/README.md#sentiment-paper-trader-and-mcp). No live trades or automatic Robinhood forwarding.
