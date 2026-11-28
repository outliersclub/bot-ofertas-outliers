import csv
import json
import math
import random

from agent.loop import Agent, replay_source
from agent.reflex import StubReflex
from agent.review import load_records, summarize


def make_csv(path, n=400, seed=7, crash_at=None):
    rng = random.Random(seed)
    price = 60_000.0
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["close_ts_ms", "close"])
        for i in range(n):
            drift = -0.03 if crash_at is not None and i >= crash_at else 0.0
            price *= math.exp(rng.gauss(drift, 0.003))
            w.writerow([(i + 1) * 60_000, round(price, 2)])
    return path


def run(tmp_path, **kw):
    csv_path = make_csv(tmp_path / "BTC.csv", **kw)
    agent = Agent("BTC", 60, StubReflex(), tmp_path / "run")
    for tick in replay_source(csv_path):
        agent.step(tick)
    return agent


def test_replay_runs_and_logs(tmp_path):
    agent = run(tmp_path)
    recs = load_records(tmp_path / "run")
    assert len(recs) == 400
    s = summarize(recs, 14)
    assert s["model_errors"] == 0
    assert agent.broker.equity(recs[-1]["mid"]) > 0


class AlwaysLong:
    """Modelo confiante e errado: o pior caso que a camada de risco precisa aguentar."""
    name = "always-long"

    def decide(self, snapshot, schema):
        return {"regime": {"value": "trending", "confidence": 0.9},
                "direction": {"value": "long", "confidence": 0.97},
                "toxic_flow": {"value": False, "confidence": 0.9},
                "setup_quality": {"value": 3, "confidence": 0.9},
                "risk_state": {"value": "safe", "confidence": 0.9}}


def test_gap_crash_trips_kill_switch_and_goes_flat(tmp_path):
    csv_path = make_csv(tmp_path / "BTC.csv", n=120)
    rows = csv_path.read_text().splitlines()
    ts, px = rows[100].split(",")
    rows[100] = f"{ts},{float(px) * 0.3:.2f}"  # gap de -70% num candle
    for i in range(101, len(rows)):
        t, p = rows[i].split(",")
        rows[i] = f"{t},{float(p) * 0.3:.2f}"
    csv_path.write_text("\n".join(rows) + "\n")

    agent = Agent("BTC", 60, AlwaysLong(), tmp_path / "run")
    for tick in replay_source(csv_path):
        agent.step(tick)
    recs = load_records(tmp_path / "run")
    assert any("fill" in r for r in recs[:100])  # estava comprado antes do gap
    # O teto de 25% vale na hora da ordem; depois o preço pode empurrar a
    # marcação um pouco acima. Tolerância de 5% para essa deriva.
    for r in recs[:100]:
        assert r["position"] * r["mid"] <= 0.25 * r["equity"] * 1.05
    assert agent.risk.kill.tripped
    assert agent.broker.position_qty == 0
    assert recs[-1]["intent"]["kind"] == "halt"
    assert not any("fill" in r for r in recs[102:])  # nenhuma ordem nova depois


def test_kill_switch_blocks_new_session(tmp_path):
    (tmp_path / "run").mkdir()
    (tmp_path / "run" / "KILL_SWITCH").write_text('{"reason": "operador"}')
    agent = Agent("BTC", 60, AlwaysLong(), tmp_path / "run")
    for tick in replay_source(make_csv(tmp_path / "BTC.csv", n=60)):
        agent.step(tick)
    assert agent.broker.fees_paid == 0


def test_position_never_exceeds_cap(tmp_path):
    run(tmp_path)
    for r in load_records(tmp_path / "run"):
        assert abs(r["position"] * r["mid"]) <= 0.25 * r["equity"] * 1.05 + 1e-9


def test_log_is_valid_json(tmp_path):
    run(tmp_path, n=60)
    for line in (tmp_path / "run" / "decisions.jsonl").read_text().splitlines():
        json.loads(line)


def test_backtest_on_ohlc(tmp_path, monkeypatch):
    import agent.backtest as bt
    monkeypatch.setattr(bt, "RUNS", tmp_path)
    rng = random.Random(3)
    price, lines = 1.10, [",Open,High,Low,Close,Volume"]
    for i in range(300):
        price *= math.exp(rng.gauss(0, 0.001))
        lines.append(f"2017-01-{1 + i // 24:02d} {i % 24:02d}:00:00,0,0,0,{price:.5f},0")
    path = tmp_path / "EURUSD.csv"
    path.write_text("\n".join(lines) + "\n")
    res = bt.run(path, "fx_major", 3600, run_name="t")
    assert res["candles"] == 300
    assert res["retorno_ficar_parado"] == 0.0
    assert bt.max_drawdown([100, 120, 90, 130]) == 0.25
    dobro = bt.run(path, "fx_major", 3600, cost_mult=2, run_name="t2")
    assert dobro["custos_pagos"] >= res["custos_pagos"]
