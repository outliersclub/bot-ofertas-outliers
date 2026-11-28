"""Backtest sobre histórico real em OHLC, com custos de cada mercado.

O que este backtest mede: o encanamento inteiro (estado, modelo, gates, Kelly,
risco, custos) sobre preços que aconteceram. Com o StubReflex, mede a heurística
de teste, não o Jev.

O que ele NÃO modela: book real (o spread e a profundidade são fixos), gaps de
abertura de ações dentro do candle, latência, fila de ordens, rolagem de swap
do forex. O resultado tende a ser otimista.

Uso:
  python -m agent.backtest data/EURUSD_1h.csv --market fx_major --bar-seconds 3600
  python -m agent.backtest data/GOOG_1d.csv --market us_stock --bar-seconds 86400
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .loop import RUNS, Agent, Tick
from .paper_broker import CostModel
from .reflex import StubReflex
from .review import load_records, summarize
from .state_engine import BookLevel, OrderBook


@dataclass(frozen=True)
class Market:
    half_spread_bps: float
    depth_notional: float  # dinheiro disponível em cada um dos 10 níveis do book
    costs: CostModel


# Estimativas de custo de varejo. Troque pelos números da sua corretora.
MARKETS = {
    # EUR/USD: spread de ~1 pip (~0,9 bp) numa corretora de varejo, sem comissão
    # separada; swap aproximado como custo fixo.
    "fx_major": Market(0.5, 1_000_000, CostModel(taker_fee_bps=0.0, extra_slippage_bps=0.5,
                                                 funding_bps_per_8h=0.3)),
    # Ação americana grande: spread de ~1-2 bps, comissão ~0, aluguel/margem
    # como custo fixo.
    "us_stock": Market(1.0, 500_000, CostModel(taker_fee_bps=0.5, extra_slippage_bps=1.0,
                                               funding_bps_per_8h=0.5)),
    # Ação líquida da B3 (ex.: PETR4): spread de ~1 centavo em ~R$ 40 (~2,5 bps),
    # emolumentos da B3 de ~3 bps por lado, corretagem zero; aluguel como custo fixo.
    "br_stock": Market(1.25, 300_000, CostModel(taker_fee_bps=3.0, extra_slippage_bps=1.0,
                                                funding_bps_per_8h=1.0)),
    # Perpétuo cripto: o padrão do loop.
    "crypto_perp": Market(1.0, 200_000, CostModel()),
}


def round_trip_bps(m: Market) -> float:
    """Custo de ida e volta: spread inteiro + 2x slippage + 2x taxa."""
    return 2 * m.half_spread_bps + 2 * m.costs.extra_slippage_bps + 2 * m.costs.taker_fee_bps


def ohlc_source(path: Path, m: Market) -> Iterator[Tick]:
    """CSV com a data na 1ª coluna e uma coluna Close. Cada linha entra como um
    candle fechado no próprio timestamp; a decisão usa só ele e os anteriores."""
    with path.open() as fh:
        reader = csv.reader(fh)
        header = next(reader)
        close_col = header.index("Close")
        for row in reader:
            ts = _parse_ts(row[0])
            close = float(row[close_col])
            hs = close * m.half_spread_bps / 1e4
            qty = m.depth_notional / close
            bids = tuple(BookLevel(close - hs * (i + 1), qty) for i in range(10))
            asks = tuple(BookLevel(close + hs * (i + 1), qty) for i in range(10))
            yield Tick(ts, close, OrderBook(ts, bids, asks))


def _parse_ts(text: str) -> int:
    fmt = "%Y-%m-%d %H:%M:%S" if " " in text else "%Y-%m-%d"
    dt = datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def max_drawdown(equities: list[float]) -> float:
    peak, worst = 0.0, 0.0
    for e in equities:
        peak = max(peak, e)
        worst = max(worst, 1 - e / peak)
    return worst


def run(path: Path, market: str, bar_seconds: int, cost_mult: float = 1.0,
        run_name: str | None = None, model=None) -> dict:
    m = MARKETS[market]
    if cost_mult != 1.0:
        c = m.costs
        m = replace(m, half_spread_bps=m.half_spread_bps * cost_mult,
                    costs=replace(c, taker_fee_bps=c.taker_fee_bps * cost_mult,
                                  extra_slippage_bps=c.extra_slippage_bps * cost_mult,
                                  funding_bps_per_8h=c.funding_bps_per_8h * cost_mult))
    run_dir = RUNS / (run_name or f"bt_{path.stem}_{market}_x{cost_mult:g}_{int(time.time())}")
    agent = Agent(path.stem, bar_seconds, model or StubReflex(), run_dir, costs=m.costs)
    first = last = None
    for tick in ohlc_source(path, m):
        agent.step(tick)
        first = first or tick.close
        last = tick.close
    recs = load_records(run_dir)
    s = summarize(recs, round_trip_bps(m))
    equities = [r["equity"] for r in recs]
    trades = sum(1 for r in recs if "fill" in r)
    return {
        "arquivo": path.name, "mercado": market, "custo_x": cost_mult,
        "candles": len(recs), "de": recs[0]["ts"], "ate": recs[-1]["ts"],
        "retorno_agente": round(equities[-1] / equities[0] - 1, 4),
        "retorno_buy_hold": round(last / first - 1, 4),
        "retorno_ficar_parado": 0.0,
        "max_drawdown_agente": round(max_drawdown(equities), 4),
        "max_drawdown_buy_hold": round(max_drawdown(
            [r["mid"] for r in recs]), 4),
        "ordens_de_entrada": trades,
        "custos_pagos": round(agent.broker.fees_paid + agent.broker.funding_paid
                              + s["slippage_cost"], 2),
        "brier_direcao": None if s["brier_direction"] is None else round(s["brier_direction"], 4),
        "decisoes_pontuadas": s["n_scored"],
        "intencoes": s["intents"],
        "kill_switch": agent.risk.kill.reason(),
        "run_dir": str(run_dir),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Backtest em histórico OHLC")
    ap.add_argument("csv", type=Path)
    ap.add_argument("--market", choices=sorted(MARKETS), required=True)
    ap.add_argument("--bar-seconds", type=int, required=True)
    ap.add_argument("--cost-mult", type=float, default=1.0)
    args = ap.parse_args()
    print(json.dumps(run(args.csv, args.market, args.bar_seconds, args.cost_mult),
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
