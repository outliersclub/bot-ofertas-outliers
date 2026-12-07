"""Baixa histórico de candles e grava no formato que agent.backtest lê.

Fontes:
- Binance Data (data.binance.vision): arquivos oficiais, sem chave.
- Yahoo Finance (query1.finance.yahoo.com): API não oficial, sem chave.

Formato de saída: CSV com cabeçalho ",Open,High,Low,Close,Volume" e a 1ª coluna no
instante em que o candle FECHOU (UTC). Isso mantém o backtest causal: a decisão
num candle só usa preços já conhecidos naquele instante.

Uso:
  python -m agent.dados binance BTCUSDT 1h 2024-01 2026-11-27
  python -m agent.dados yahoo SPY 1h
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import time
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parent.parent / "data"
UA = {"User-Agent": "Mozilla/5.0 (backtest)"}
INTERVAL_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}


def _get(url: str) -> bytes:
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers=UA), timeout=30) as resp:
                return resp.read()
        except HTTPError as exc:
            if exc.code == 404:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError(f"falhou: {url}")


def _fmt(ts_s: float) -> str:
    return datetime.fromtimestamp(ts_s, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _binance_rows(raw: bytes) -> list[list[str]]:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        text = zf.read(zf.namelist()[0]).decode()
    rows = []
    for r in csv.reader(io.StringIO(text)):
        if not r or not r[0].isdigit():
            continue  # alguns arquivos têm cabeçalho
        close_time = int(r[6])
        # A partir de 2025 os arquivos spot usam microssegundos, antes milissegundos.
        close_s = (close_time + 1) / (1e6 if close_time > 1e14 else 1e3)
        rows.append([_fmt(close_s), r[1], r[2], r[3], r[4], r[5]])
    return rows


def binance(symbol: str, interval: str, start_month: str, end_day: str) -> Path:
    base = f"https://data.binance.vision/data/spot"
    end = date.fromisoformat(end_day)
    y, m = map(int, start_month.split("-"))
    rows: list[list[str]] = []
    while (y, m) < (end.year, end.month):  # meses fechados: arquivo mensal
        name = f"{symbol}-{interval}-{y}-{m:02d}"
        rows += _binance_rows(_get(f"{base}/monthly/klines/{symbol}/{interval}/{name}.zip"))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    day = date(end.year, end.month, 1)
    while day <= end:  # mês corrente: arquivos diários
        name = f"{symbol}-{interval}-{day.isoformat()}"
        try:
            rows += _binance_rows(_get(f"{base}/daily/klines/{symbol}/{interval}/{name}.zip"))
        except HTTPError:
            pass  # o arquivo do dia mais recente pode ainda não ter saído
        day += timedelta(days=1)
    return _write(f"{symbol}_{interval}_binance.csv", rows)


def yahoo(ticker: str, interval: str) -> Path:
    span = 729 * 86400 if interval.endswith("h") or interval.endswith("m") else 20 * 365 * 86400
    now = int(time.time())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?period1={now - span}&period2={now}&interval={interval}")
    res = json.loads(_get(url))["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    step = INTERVAL_SECONDS[interval]
    rows = []
    for i, ts in enumerate(res["timestamp"]):
        if q["close"][i] is None:
            continue
        # Yahoo marca o candle pela abertura; o fechamento é conhecido 1 intervalo depois.
        rows.append([_fmt(ts + step), q["open"][i], q["high"][i], q["low"][i],
                     q["close"][i], q["volume"][i] or 0])
    safe = ticker.replace("=", "").replace("^", "").replace(".", "_")
    return _write(f"{safe}_{interval}_yahoo.csv", rows)


def _write(name: str, rows: list[list]) -> Path:
    rows.sort(key=lambda r: r[0])
    dedup = [r for i, r in enumerate(rows) if i == 0 or r[0] != rows[i - 1][0]]
    DATA.mkdir(exist_ok=True)
    path = DATA / name
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["", "Open", "High", "Low", "Close", "Volume"])
        w.writerows(dedup)
    print(f"{path}: {len(dedup)} candles, {dedup[0][0]} a {dedup[-1][0]}")
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description="Baixa histórico de candles")
    sub = ap.add_subparsers(dest="fonte", required=True)
    b = sub.add_parser("binance")
    b.add_argument("symbol")
    b.add_argument("interval")
    b.add_argument("start_month", help="AAAA-MM")
    b.add_argument("end_day", help="AAAA-MM-DD")
    y = sub.add_parser("yahoo")
    y.add_argument("ticker")
    y.add_argument("interval")
    args = ap.parse_args()
    if args.fonte == "binance":
        binance(args.symbol, args.interval, args.start_month, args.end_day)
    else:
        yahoo(args.ticker, args.interval)


if __name__ == "__main__":
    main()
