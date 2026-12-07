import json
import math
import random

import pytest

from agent.paper_broker import CostModel, PaperBroker
from agent.policy import (Intent, PolicyParams, decide, kelly_fraction, size_from_kelly,
                          target_qty)
from agent.reflex import StubReflex, judge
from agent.risk import KillSwitch, RiskLimits, RiskManager
from agent.review import Outcome, brier, direction_outcomes, propose_schema
from agent.schema import SchemaError, load_schema, parse_decision
from agent.state_engine import (Bar, BookLevel, LookaheadError, OrderBook, PortfolioView,
                                StateEngine, estimate_tokens)


def book(ts=1000, mid=100.0, half=0.05, qb=1.0, qa=1.0):
    return OrderBook(ts, tuple(BookLevel(mid - half * (i + 1), qb) for i in range(10)),
                     tuple(BookLevel(mid + half * (i + 1), qa) for i in range(10)))


def portfolio(eq=10_000.0, peak=10_000.0, day=10_000.0, pos=0.0):
    return PortfolioView(pos, eq, peak, day)


def raw(direction="long", conf=0.85, quality=2, risk="safe", regime="trending", toxic=False):
    return {"regime": {"value": regime, "confidence": 0.7},
            "direction": {"value": direction, "confidence": conf},
            "toxic_flow": {"value": toxic, "confidence": 0.7},
            "setup_quality": {"value": quality, "confidence": 0.7},
            "risk_state": {"value": risk, "confidence": 0.7}}


# --- motor de estado ---------------------------------------------------------

def test_snapshot_basic_fields():
    eng = StateEngine("BTC", 60)
    bars = [Bar(i * 60_000, 100 + i * 0.1) for i in range(31)]
    snap = eng.build(31 * 60_000, book(ts=31 * 60_000, qb=3, qa=1), bars,
                     portfolio(eq=9_000, peak=10_000))
    assert snap.mid == pytest.approx(100.0)
    assert snap.spread_bps == pytest.approx(10.0)
    assert snap.imbalance == pytest.approx(0.5)
    assert snap.drawdown == pytest.approx(0.10)
    assert snap.realized_vol > 0


@pytest.mark.parametrize("where", ["book", "bar", "extra"])
def test_lookahead_rejected(where):
    eng = StateEngine("BTC", 60)
    t = 10_000
    b = book(ts=t + 1 if where == "book" else t)
    bars = [Bar(t + 1 if where == "bar" else t - 60_000, 100.0)]
    extras = {"funding": (t + 1, 0.01)} if where == "extra" else None
    with pytest.raises(LookaheadError):
        eng.build(t, b, bars, portfolio(), extras)


def test_snapshot_under_token_budget():
    eng = StateEngine("ETHUSDT", 60)
    bars = [Bar(i, 100 + math.sin(i)) for i in range(40)]
    extras = {f"x{i}": (0, 1.2345) for i in range(5)}
    text = eng.build(100, book(ts=100), bars, portfolio(), extras).to_prompt()
    assert estimate_tokens(text) <= 400


def test_crossed_book_rejected():
    with pytest.raises(ValueError):
        OrderBook(0, (BookLevel(101, 1),), (BookLevel(100, 1),))


# --- schema ------------------------------------------------------------------

def test_schema_parses_valid():
    d = parse_decision(raw(), "v1")
    assert d.direction.value == "long" and d.setup_quality.value == 2


@pytest.mark.parametrize("patch", [
    {"regime": {"value": "bull", "confidence": 0.5}},
    {"direction": {"value": "long", "confidence": 1.5}},
    {"toxic_flow": {"value": "no", "confidence": 0.5}},
    {"setup_quality": {"value": 4, "confidence": 0.5}},
    {"setup_quality": {"value": True, "confidence": 0.5}},
    {"risk_state": {"value": "fine", "confidence": 0.5}},
])
def test_schema_rejects_invalid(patch):
    r = raw()
    r.update(patch)
    with pytest.raises(SchemaError):
        parse_decision(r, "v1")


def test_active_schema_has_no_risk_numbers():
    schema = load_schema()
    text = json.dumps(schema).lower()
    for forbidden in ("max_drawdown", "kelly", "max_position", "daily_loss"):
        assert forbidden not in text


# --- policy ------------------------------------------------------------------

def test_gate_fires_only_when_all_conditions_hold():
    assert decide(parse_decision(raw(), "v1")).kind == "trade"
    assert decide(parse_decision(raw(conf=0.80), "v1")).kind == "hold"  # precisa > 0.80
    assert decide(parse_decision(raw(quality=1), "v1")).kind == "hold"
    assert decide(parse_decision(raw(risk="near_limit"), "v1")).kind == "hold"
    assert decide(parse_decision(raw(direction="neutral", conf=0.9), "v1")).kind == "hold"
    assert decide(parse_decision(raw(toxic=True), "v1")).kind == "hold"
    assert decide(parse_decision(raw(risk="reduce"), "v1")).kind == "flatten"


def test_escalation_rules():
    assert decide(parse_decision(raw(conf=0.59), "v1")).kind == "escalate"
    assert decide(parse_decision(raw(regime="crisis", conf=0.95), "v1")).kind == "escalate"
    assert decide(None).kind == "hold"


def test_kelly_capped_at_quarter():
    assert kelly_fraction(0.5, 1.0) == 0.0
    assert kelly_fraction(0.9, 1.5) == pytest.approx(0.9 - 0.1 / 1.5)
    greedy = PolicyParams(kelly_fraction=1.0)
    assert size_from_kelly(0.9, greedy) == pytest.approx(0.25 * kelly_fraction(0.9, 1.5))


def test_short_has_negative_size():
    intent = decide(parse_decision(raw(direction="short", conf=0.9), "v1"))
    assert intent.side == "sell" and intent.risk_frac < 0


# --- risco -------------------------------------------------------------------

@pytest.fixture
def rm(tmp_path):
    return RiskManager(RiskLimits(), KillSwitch(tmp_path / "KILL"))


def test_limits_cannot_exceed_15pct_drawdown():
    with pytest.raises(ValueError):
        RiskLimits(max_drawdown=0.30)


def test_drawdown_trips_kill_switch_and_blocks_new_risk(rm):
    rm.check_portfolio(equity=8_400, peak_equity=10_000, day_start_equity=8_400)
    assert rm.kill.tripped
    assert not rm.check_order(1.0, 0.0, 100, 8_400, 1).allowed
    v = rm.check_order(-1.0, 2.0, 100, 8_400, 1)  # zerar parcial continua permitido
    assert v.allowed and v.qty == -1.0
    assert not rm.check_order(-3.0, 2.0, 100, 8_400, 1).allowed  # inverter não


def test_daily_loss_trips(rm):
    rm.check_portfolio(equity=9_690, peak_equity=10_000, day_start_equity=10_000)
    assert rm.kill.tripped


def test_kill_switch_survives_restart(tmp_path):
    KillSwitch(tmp_path / "KILL").trip("teste")
    fresh = RiskManager(RiskLimits(), KillSwitch(tmp_path / "KILL"))
    assert not fresh.check_order(1.0, 0.0, 100, 10_000, 1).allowed


def test_position_and_order_caps(rm):
    v = rm.check_order(1_000.0, 0.0, 100, 10_000, 1)
    assert v.allowed and v.qty == pytest.approx(10.0)  # 10% do equity por ordem
    v = rm.check_order(10.0, 20.0, 100, 10_000, 1)
    assert v.allowed and v.qty == pytest.approx(5.0)  # posição máx. 25 unidades
    assert not rm.check_order(1.0, 25.0, 100, 10_000, 1).allowed
    assert not rm.check_order(1.0, 0.0, 100, 10_000, 50).allowed  # spread


def test_risk_layer_never_reads_model_output():
    import inspect
    import agent.risk as risk_mod
    src = inspect.getsource(risk_mod)
    for forbidden in ("from .schema", "from .reflex", "from .policy", "import agent"):
        assert forbidden not in src


# --- corretora ---------------------------------------------------------------

def test_broker_costs_reduce_equity_on_round_trip():
    br = PaperBroker(10_000, CostModel(taker_fee_bps=5, extra_slippage_bps=2))
    b = book()
    br.market_order(5.0, b)
    br.market_order(-5.0, b)
    assert br.position_qty == 0
    assert br.equity(100.0) < 10_000
    assert br.fees_paid > 0


def test_broker_sweeps_depth():
    br = PaperBroker(10_000, CostModel(taker_fee_bps=0, extra_slippage_bps=0))
    fill = br.market_order(3.0, book(half=0.1))  # 1 unidade por nível
    assert fill.price == pytest.approx((100.1 + 100.2 + 100.3) / 3)


def test_target_qty_sizes_by_stop_distance():
    eng = StateEngine("BTC", 60)
    rng = random.Random(1)
    bars = [Bar(i, 100 * math.exp(rng.gauss(0, 0.002) * i ** 0.5)) for i in range(31)]
    snap = eng.build(100, book(ts=100), bars, portfolio())
    q = target_qty(Intent("trade", "buy", 0.01), snap, 10_000)
    assert q > 0
    assert target_qty(Intent("hold"), snap, 10_000) == 0


# --- reflexo -----------------------------------------------------------------

def test_judge_turns_bad_output_into_none():
    class Broken:
        name = "broken"

        def decide(self, s, schema):
            return {"regime": "x"}

    eng = StateEngine("BTC", 60)
    snap = eng.build(100, book(ts=100), [Bar(i, 100.0 + i) for i in range(31)], portfolio())
    decision, _, err = judge(Broken(), snap, load_schema())
    assert decision is None and err.startswith("schema")
    decision, _, err = judge(StubReflex(), snap, load_schema())
    assert decision is not None and err is None


# --- revisão -----------------------------------------------------------------

def test_brier():
    assert brier([Outcome(1.0, 1), Outcome(0.0, 0)]) == 0
    assert brier([Outcome(0.5, 1), Outcome(0.5, 0)]) == pytest.approx(0.25)
    assert brier([]) is None


def test_outcomes_require_move_beyond_costs():
    recs = [{"mid": 100.0, "decision": {"direction": {"value": "long", "confidence": 0.9}}}]
    recs += [{"mid": 100.05}] * 3 + [{"mid": 100.05}]
    assert direction_outcomes(recs, cost_bps=14)[0].y == 0  # 5 bps < custo
    recs[4] = {"mid": 101.0}
    assert direction_outcomes(recs, cost_bps=14)[0].y == 1


def test_no_schema_rewrite_on_small_sample():
    summary = {"n_scored": 50, "brier_direction": 0.4, "calibration": []}
    assert propose_schema(summary, load_schema()) is None


def test_schema_rewrite_only_touches_prompts():
    summary = {"n_scored": 500, "brier_direction": 0.3,
               "calibration": [{"bucket": "0.8-0.9", "n": 100, "mean_p": 0.85,
                                "hit_rate": 0.55}]}
    active = load_schema()
    cand = propose_schema(summary, active)
    assert cand["version"] == "v2" and cand["parent"] == "v1"
    for name, q in cand["questions"].items():
        assert {k: v for k, v in q.items() if k != "prompt"} == \
            {k: v for k, v in active["questions"][name].items() if k != "prompt"}


def test_binance_parser_handles_ms_and_us():
    import io
    import zipfile
    from agent.dados import _binance_rows

    def zipped(text):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("k.csv", text)
        return buf.getvalue()

    ms = "1704067200000,1,2,0.5,1.5,10,1704070799999,0,0,0,0,0\n"  # 2024, milissegundos
    us = "1735689600000000,1,2,0.5,1.5,10,1735693199999999,0,0,0,0,0\n"  # 2025, microssegundos
    assert _binance_rows(zipped(ms))[0][0] == "2024-01-01 01:00:00"
    assert _binance_rows(zipped(us))[0][0] == "2025-01-01 01:00:00"
    assert _binance_rows(zipped("open_time,open\n" + ms))[0][4] == "1.5"
