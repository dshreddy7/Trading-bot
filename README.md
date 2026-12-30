# Agentic Quant Lab

**Risk-first, auditable architecture for systematic trading research.**

A small Python reference implementation for experimenting with separated strategy, risk, and execution responsibilities. The objective is not to claim alpha, but to demonstrate how a trading research workflow can be reproducible, governed, and evaluated before integrating any real infrastructure.

**v0.1 · Python 3.11+ · No runtime dependencies · Simulation only**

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
