"""Policy: transforma o julgamento do Jev numa intenção de ordem.

Todo threshold mora aqui, em código. O Jev não escolhe tamanho nem limite.
A saída desta camada ainda passa pela camada de risco antes de virar ordem.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .schema import Decision
from .state_engine import Snapshot


@dataclass(frozen=True)
class PolicyParams:
    min_setup_quality: int = 2
    min_direction_conf: float = 0.80  # estritamente acima
    escalate_below_conf: float = 0.60
    kelly_fraction: float = 0.25  # teto: quarter Kelly
    reward_risk: float = 1.5  # take-profit / stop, usado como b no Kelly
    stop_vol_mult: float = 2.0  # stop = 2 x volatilidade por candle
    block_on_toxic_flow: bool = True


@dataclass(frozen=True)
class Intent:
    kind: str  # "trade", "hold", "flatten" ou "escalate"
    side: str | None = None  # "buy" ou "sell"
    risk_frac: float = 0.0  # fração do equity arriscada até o stop, com sinal
    reason: str = ""


def kelly_fraction(p_win: float, reward_risk: float) -> float:
    """Kelly completo para aposta binária: f* = p - (1 - p) / b. Mínimo 0."""
    if reward_risk <= 0:
        raise ValueError("reward_risk precisa ser > 0")
    return max(0.0, p_win - (1.0 - p_win) / reward_risk)


def size_from_kelly(p_win: float, params: PolicyParams) -> float:
    """Fração do equity arriscada, limitada a kelly_fraction x Kelly (<= 0.25)."""
    frac = min(params.kelly_fraction, 0.25)
    return frac * kelly_fraction(p_win, params.reward_risk)


def decide(decision: Decision | None, params: PolicyParams = PolicyParams()) -> Intent:
    if decision is None:
        return Intent("hold", reason="sem decisão válida do modelo")

    conf = decision.direction.confidence
    if decision.regime.value == "crisis":
        return Intent("escalate", reason="regime crisis: releitura profunda")
    if conf < params.escalate_below_conf:
        return Intent("escalate", reason=f"confiança {conf:.2f} < {params.escalate_below_conf}")

    if decision.risk_state.value == "reduce":
        return Intent("flatten", reason="risk_state reduce")
    if decision.direction.value == "neutral":
        return Intent("hold", reason="direção neutra")
    if decision.setup_quality.value < params.min_setup_quality:
        return Intent("hold", reason=f"setup_quality {decision.setup_quality.value}")
    if conf <= params.min_direction_conf:
        return Intent("hold", reason=f"confiança {conf:.2f} <= {params.min_direction_conf}")
    if decision.risk_state.value != "safe":
        return Intent("hold", reason=f"risk_state {decision.risk_state.value}")
    if params.block_on_toxic_flow and decision.toxic_flow.value:
        return Intent("hold", reason="toxic_flow")

    risk_frac = size_from_kelly(conf, params)
    if risk_frac <= 0:
        return Intent("hold", reason="Kelly <= 0")
    sign = 1.0 if decision.direction.value == "long" else -1.0
    return Intent("trade", side="buy" if sign > 0 else "sell",
                  risk_frac=sign * risk_frac,
                  reason=f"p={conf:.2f} kelly_frac={risk_frac:.4f}")


HORIZON_BARS = 4


def stop_distance_frac(snapshot: Snapshot, params: PolicyParams) -> float:
    """Distância do stop como fração do preço: k x vol por candle x sqrt(horizonte),
    com piso de 3x o spread para não dimensionar em cima de ruído."""
    vol_stop = params.stop_vol_mult * snapshot.realized_vol * math.sqrt(HORIZON_BARS)
    return max(vol_stop, 3 * snapshot.spread_bps / 1e4, 1e-4)


def target_qty(intent: Intent, snapshot: Snapshot, equity: float,
               params: PolicyParams = PolicyParams()) -> float:
    """Converte risco em quantidade: notional = risco / distância do stop.
    O resultado ainda passa pelo RiskManager, que corta ao limite de posição."""
    if intent.kind != "trade" or snapshot.mid <= 0:
        return 0.0
    notional = intent.risk_frac * equity / stop_distance_frac(snapshot, params)
    return notional / snapshot.mid
