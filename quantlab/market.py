"""Read-only historical market data and stock discovery."""
from __future__ import annotations
import csv
import io
import json
import os
import re
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .engine import Bar
from .cli import read_bars

SYMBOL = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,14}$")
DEMO = Path(__file__).with_name("web") / "synthetic_bars.csv"


def ticker(value):
    symbol = str(value).strip().upper()
    if not SYMBOL.fullmatch(symbol):
        raise ValueError("Enter a valid stock ticker.")
    return symbol


def credentials():
    key, secret = os.getenv("APCA_API_KEY_ID"), os.getenv("APCA_API_SECRET_KEY")
    if not key or not secret:
        raise ValueError("Real data requires APCA_API_KEY_ID and APCA_API_SECRET_KEY on the server. Configure them, or import a historical CSV.")
    return {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}


def request_json(url, headers, data=None):
    request = Request(url, data=json.dumps(data).encode() if data is not None else None,
                      headers={**headers, "Accept":"application/json", "Content-Type":"application/json"})
    try:
        with urlopen(request, timeout=25) as response:
            return json.loads(response.read(16_000_000))
    except HTTPError as exc:
        raise ValueError(f"Data/AI provider returned HTTP {exc.code}; check your credentials, plan, or request limits.") from None
    except (URLError, TimeoutError, json.JSONDecodeError):
        raise ValueError("Provider unavailable. Check your internet connection and credentials.") from None


def asset_catalog():
    records = request_json("https://paper-api.alpaca.markets/v2/assets?" +
                           urlencode({"status":"active","asset_class":"us_equity"}), credentials())
    return [{"symbol":a["symbol"],"name":a.get("name",a["symbol"]),"exchange":a.get("exchange","")}
            for a in records if a.get("symbol") and a.get("status")=="active"]


def history(symbol, start, end):
    symbol = ticker(symbol)
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    # Exclude today's potentially incomplete daily bar.
    if first > last or last >= date.today() or (last-first).days > 3660:
        raise ValueError("Choose an ordered historical range of up to 10 years, ending before today.")
    feed = os.getenv("ALPACA_FEED", "iex")
    if feed not in ("iex","sip","delayed_sip","otc"):
        raise ValueError("Unsupported ALPACA_FEED.")
    params = {"symbols":symbol,"timeframe":"1Day","start":first.isoformat(),
              "end":(last+timedelta(days=1)).isoformat(),"adjustment":"split",
              "feed":feed,"limit":10000}
    result = {}
    for _ in range(20):
        payload = request_json("https://data.alpaca.markets/v2/stocks/bars?"+urlencode(params), credentials())
        for row in (payload.get("bars") or {}).get(symbol, []):
            day = row["t"][:10]
            if first.isoformat() <= day <= last.isoformat():
                result[day] = Bar(day, Decimal(str(row["o"])), Decimal(str(row["c"])))
        token = payload.get("next_page_token")
        if not token:
            break
        params["page_token"] = token
    else:
        raise ValueError("Too many data pages; shorten the range.")
    if not result:
        raise ValueError("No bars returned for this ticker/date range and data feed.")
    return [result[d] for d in sorted(result)], f"Alpaca • {feed.upper()} • split-adjusted daily bars"


def parse_csv(text):
    if len(text) > 2_000_000:
        raise ValueError("CSV must be under 2 MB.")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames:
        raise ValueError("CSV must have a header.")
    reader.fieldnames = [x.strip().lower() for x in reader.fieldnames]
    if "date" in reader.fieldnames and "timestamp" not in reader.fieldnames:
        reader.fieldnames = ["timestamp" if x=="date" else x for x in reader.fieldnames]
    if not {"timestamp","open","close"} <= set(reader.fieldnames):
        raise ValueError("CSV requires Date (or timestamp), Open, Close columns.")
    bars=[]
    for r in reader:
        stamp = date.fromisoformat(r["timestamp"][:10]).isoformat()
        bars.append(Bar(stamp, Decimal(r["open"]), Decimal(r["close"])))
    if not bars or len(bars)>5000:
        raise ValueError("CSV must contain 1–5,000 daily bars.")
    return sorted(bars,key=lambda b:b.timestamp)
