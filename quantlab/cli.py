"""Command-line interface. No API keys, live prices or real order capability."""
from __future__ import annotations
import argparse
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from .engine import Bar, MovingAverageAgent, RiskPolicy, run_backtest


def read_bars(path: Path) -> list[Bar]:
    bars = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not {"timestamp", "open", "close"} <= set(reader.fieldnames):
            raise ValueError("CSV requires timestamp, open, close")
        for line, row in enumerate(reader, 2):
            try:
                date = datetime.strptime(row["timestamp"], "%Y-%m-%d").date().isoformat()
                bars.append(Bar(date, Decimal(row["open"]), Decimal(row["close"])))
            except (ValueError, InvalidOperation, TypeError) as exc:
                raise ValueError(f"invalid bar at CSV line {line}: {exc}") from exc
    return bars


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--out", default=Path("runs/demo"), type=Path)
    parser.add_argument("--initial-cash", default=Decimal("10000"), type=Decimal)
    parser.add_argument("--fast", default=3, type=int)
    parser.add_argument("--slow", default=6, type=int)
    parser.add_argument("--max-allocation", default=Decimal("0.20"), type=Decimal)
    parser.add_argument("--max-drawdown", default=Decimal("0.10"), type=Decimal)
    parser.add_argument("--fee-bps", default=Decimal("5"), type=Decimal)
    parser.add_argument("--slippage-bps", default=Decimal("10"), type=Decimal)
    args = parser.parse_args(argv)
    try:
        policy = RiskPolicy(args.max_allocation, args.max_drawdown, args.fee_bps, args.slippage_bps)
        result = run_backtest(read_bars(args.data), MovingAverageAgent(args.fast, args.slow),
                              policy, args.initial_cash)
        args.out.mkdir(parents=True, exist_ok=True)
        summary = json.dumps(result.summary, default=str, indent=2) + "\n"
        (args.out / "summary.json").write_text(summary, encoding="utf-8")
        with (args.out / "audit.jsonl").open("w", encoding="utf-8") as handle:
            for event in result.events:
                handle.write(json.dumps(event, default=str) + "\n")
        print(summary, end="")
    except (ValueError, OSError, InvalidOperation) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
