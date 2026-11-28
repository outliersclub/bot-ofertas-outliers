"""Loop ao vivo (paper trading).

Ordem fixa em cada candle:
  1. dados -> motor de estado (checagem causal)
  2. risco checa o portfólio (pode disparar o kill switch)
  3. stop / take-profit em código
  4. Jev julga o snapshot (erro ou timeout = HOLD)
  5. policy aplica os gates e o Kelly
  6. risco checa a ordem
  7. corretora simulada executa
  8. tudo vai para o log JSONL que a revisão noturna lê

Uso:
  python -m agent.loop --replay data/sample.csv
  python -m agent.loop --binance BTCUSDT --bars 60   (dados públicos, sem chave)
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator
from urllib.request import urlopen

from .paper_broker import CostModel, PaperBroker
from .policy import PolicyParams, decide, stop_distance_frac, target_qty
from .reflex import ReflexModel, StubReflex, judge
from .risk import KillSwitch, RiskLimits, RiskManager
from .schema import load_schema
from .state_engine import Bar, BookLevel, OrderBook, PortfolioView, StateEngine

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"


@dataclass(frozen=True)
class Tick:
    ts_ms: int  # instante da decisão = fechamento do candle
    close: float
    book: OrderBook


def replay_source(path: Path, half_spread_bps: float = 1.0,
                  depth_qty: float = 5.0) -> Iterator[Tick]:
    """CSV com colunas close_ts_ms,close. O book é sintético (spread fixo e
    profundidade fixa), então o resultado do replay é otimista em custos."""
    with path.open() as fh:
        for row in csv.DictReader(fh):
            ts, close = int(row["close_ts_ms"]), float(row["close"])
            hs = close * half_spread_bps / 1e4
            bids = tuple(BookLevel(close - hs * (i + 1), depth_qty) for i in range(10))
            asks = tuple(BookLevel(close + hs * (i + 1), depth_qty) for i in range(10))
            yield Tick(ts, close, OrderBook(ts, bids, asks))


def binance_source(symbol: str, interval: str = "1m", bars: int = 60) -> Iterator[Tick]:
    """Dados públicos da Binance (sem chave, sem ordens). Espera o candle fechar
    e só então lê o book, para manter a ordem causal."""
    base = "https://api.binance.com/api/v3"
    for _ in range(bars):
        klines = json.load(urlopen(f"{base}/klines?symbol={symbol}&interval={interval}&limit=2"))
        last_closed = klines[-2]
        depth = json.load(urlopen(f"{base}/depth?symbol={symbol}&limit=20"))
        now = int(time.time() * 1000)
        book = OrderBook(
            now,
            tuple(BookLevel(float(p), float(q)) for p, q in depth["bids"]),
            tuple(BookLevel(float(p), float(q)) for p, q in depth["asks"]),
        )
        yield Tick(now, float(last_closed[4]), book)
        next_close = int(klines[-1][6])
        time.sleep(max(1.0, (next_close - now) / 1000 + 1))


class Agent:
    def __init__(self, symbol: str, bar_seconds: int, model: ReflexModel,
                 run_dir: Path, starting_cash: float = 10_000.0,
                 limits: RiskLimits = RiskLimits(), params: PolicyParams = PolicyParams(),
                 costs: CostModel = CostModel()) -> None:
        self.engine = StateEngine(symbol, bar_seconds)
        self.model = model
        self.schema = load_schema()
        self.params = params
        self.broker = PaperBroker(starting_cash, costs)
        self.risk = RiskManager(limits, KillSwitch(run_dir / "KILL_SWITCH"))
        self.bar_seconds = bar_seconds
        self.bars: list[Bar] = []
        self.peak = starting_cash
        self.day_start = starting_cash
        self.day = None
        self.stop_price: float | None = None
        self.take_price: float | None = None
        run_dir.mkdir(parents=True, exist_ok=True)
        self.log = (run_dir / "decisions.jsonl").open("a")
        self.escalations = (run_dir / "escalations.jsonl").open("a")

    def step(self, tick: Tick) -> dict:
        self.bars.append(Bar(tick.ts_ms, tick.close))
        self.bars = self.bars[-200:]
        mid = (tick.book.bids[0].price + tick.book.asks[0].price) / 2
        if len(self.bars) > 1:
            self.broker.charge_funding(mid, self.bar_seconds)

        day = tick.ts_ms // 86_400_000
        equity = self.broker.equity(mid)
        if day != self.day:
            self.day, self.day_start = day, equity
        self.peak = max(self.peak, equity)
        self.risk.check_portfolio(equity, self.peak, self.day_start)

        snap = self.engine.build(tick.ts_ms, tick.book, self.bars, PortfolioView(
            self.broker.position_qty, equity, self.peak, self.day_start))
        record: dict = {"ts": tick.ts_ms, "mid": mid, "equity": equity,
                        "position": self.broker.position_qty, "snapshot": snap.to_prompt()}

        if self.risk.kill.tripped:
            if self.broker.position_qty:
                record["exit"] = self._flatten(tick, snap.spread_bps, equity, "kill switch")
            record["intent"] = {"kind": "halt", "reason": self.risk.kill.reason()}
            return self._write(record)

        if self.broker.position_qty and self._exit_hit(mid):
            record["exit"] = self._flatten(tick, snap.spread_bps, equity, "stop/take")

        if len(self.bars) < self.engine.vol_window:
            record["intent"] = {"kind": "hold", "reason": "aquecendo histórico"}
            return self._write(record)

        decision, latency, error = judge(self.model, snap, self.schema)
        record["latency_ms"] = round(latency * 1000, 2)
        record["model"] = self.model.name
        record["schema_version"] = self.schema["version"]
        if error:
            record["model_error"] = error
        if decision:
            record["decision"] = {k: asdict(getattr(decision, k)) for k in (
                "regime", "direction", "toxic_flow", "setup_quality", "risk_state")}

        intent = decide(decision, self.params)
        record["intent"] = asdict(intent)

        if intent.kind == "escalate":
            self.escalations.write(json.dumps(record) + "\n")
            self.escalations.flush()
            if self.broker.position_qty:
                record["exit"] = self._flatten(tick, snap.spread_bps, equity, intent.reason)
        elif intent.kind == "flatten" and self.broker.position_qty:
            record["exit"] = self._flatten(tick, snap.spread_bps, equity, intent.reason)
        elif intent.kind == "trade":
            want = target_qty(intent, snap, equity, self.params)
            delta = want - self.broker.position_qty
            verdict = self.risk.check_order(delta, self.broker.position_qty, mid,
                                            equity, snap.spread_bps)
            record["risk"] = asdict(verdict)
            if verdict.allowed:
                fill = self.broker.market_order(verdict.qty, tick.book)
                record["fill"] = asdict(fill)
                stop = stop_distance_frac(snap, self.params)
                sign = 1 if self.broker.position_qty > 0 else -1
                entry = self.broker.entry_price
                self.stop_price = entry * (1 - sign * stop)
                self.take_price = entry * (1 + sign * stop * self.params.reward_risk)
        return self._write(record)

    def _exit_hit(self, mid: float) -> bool:
        if self.stop_price is None or self.take_price is None:
            return False
        if self.broker.position_qty > 0:
            return mid <= self.stop_price or mid >= self.take_price
        return mid >= self.stop_price or mid <= self.take_price

    def _flatten(self, tick: Tick, spread_bps: float, equity: float, why: str) -> dict:
        qty = -self.broker.position_qty
        mid = (tick.book.bids[0].price + tick.book.asks[0].price) / 2
        verdict = self.risk.check_order(qty, self.broker.position_qty, mid, equity, spread_bps)
        if not verdict.allowed:
            return {"why": why, "blocked": verdict.reason}
        fill = self.broker.market_order(verdict.qty, tick.book)
        if self.broker.position_qty == 0:
            self.stop_price = self.take_price = None
        return {"why": why, "fill": asdict(fill)}

    def _write(self, record: dict) -> dict:
        self.log.write(json.dumps(record) + "\n")
        self.log.flush()
        return record

    def summary(self, mid: float) -> dict:
        b = self.broker
        return {"equity": round(b.equity(mid), 2), "realized_pnl": round(b.realized_pnl, 2),
                "fees": round(b.fees_paid, 2), "funding": round(b.funding_paid, 2),
                "position": b.position_qty, "kill_switch": self.risk.kill.reason()}


def main() -> None:
    ap = argparse.ArgumentParser(description="Agente em paper trading")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--replay", type=Path)
    src.add_argument("--binance")
    ap.add_argument("--bar-seconds", type=int, default=60)
    ap.add_argument("--bars", type=int, default=60)
    ap.add_argument("--run", default=time.strftime("%Y%m%d"))
    args = ap.parse_args()

    symbol = args.binance or args.replay.stem
    agent = Agent(symbol, args.bar_seconds, StubReflex(), RUNS / args.run)
    ticks = replay_source(args.replay) if args.replay else binance_source(
        args.binance, bars=args.bars)
    mid = 0.0
    for tick in ticks:
        agent.step(tick)
        mid = tick.close
    print(json.dumps(agent.summary(mid), indent=2))


if __name__ == "__main__":
    main()
