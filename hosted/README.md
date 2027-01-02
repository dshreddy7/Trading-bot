# Agentic Quant Lab — hosted strategy-chat edition

This directory contains the same Worker module deployed to the private Quant Lab dashboard. It is an AI-assisted extension of the Python research harness in the repository root. No private deployment identity, credentials, account data or provider keys are included.

## Run from GitHub or Codex

Requires Node.js 20+; there are no package dependencies.

```bash
cd hosted
npm test
npm run dev
```

Open http://127.0.0.1:8765. The local adapter binds only to loopback. A Cloudflare Worker host can serve `worker/index.js` directly using its standard Worker deployment configuration.

## Features

- Real historical US-equity data and symbol discovery through Alpaca's read-only data and paper asset endpoints. Use an Alpaca **paper** key/secret in the connection form or server environment variables `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY`. It is not an exact Robinhood catalog.
- Historical CSV import and explicitly labeled synthetic demonstration. The real-data mode is selected by default.
- Natural-language strategy chat with a deterministic local parser or optional OpenAI generation. Example: “Buy when RSI(14) is below 30. Sell when RSI(14) is above 70.” Review and apply generated rules before executing a backtest. The optional OpenAI key is supplied in the session or via `OPENAI_API_KEY`; `OPENAI_MODEL` can override the server-side model.
- Causal close-based technical indicators and next-open simulated fills. Conditions support close, SMA, EMA, RSI, rate of change, position return, numeric comparisons, crosses and one-level AND/OR groups.
- Portfolio charts, independent risk limits, browser-session manual paper account and audit export.

Session credentials remain in the tab's memory and are sent only to the local/private application and fixed provider endpoints. Do not commit real keys. Provider requests and AI generation are tested using mocked responses; actual access depends on your own credentials, data entitlement and network. No real orders are submitted. This is an educational prototype, not investment advice.

See the root license and upstream resource attribution.
## News sentiment watchlist

Manage 1–20 tickers, initially TSLA, AAPL, MSFT, SPY, SPCE, ANT, RIVN, COGT and TWLO. The active visible browser tab checks Alpaca's real ticker-tagged news about once a minute (no overlapping requests); manual refresh, pause, ticker edits and 6/24/48-hour lookbacks are supported. Watchlist and polling preferences are saved locally, not credentials. No synthetic news. Each card links original articles and shows source, publication and assessment times, confidence and evidence. Scores are news research labels, not trading instructions: 5 Best buy, 4 Buy, 3 Sell, 2 Sell all, 1 Can't determine. Local heuristic yields 4, 3 or 1 only; optional OpenAI mode supports 5/2 only with high model confidence and evidence from at least two distinct source names (not proof of true independence). No news, ambiguity or stale/failed data produces a can't-determine state. Repeated article fingerprints skip AI reanalysis. Provider rate limits, article sample limits, model errors and browser inactivity can affect freshness; the tab does not monitor 24/7. Optional AI mode may incur API charges. No orders are sent.
