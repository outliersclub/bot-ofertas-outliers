"""Camada REFLEXO: quem julga cada candle.

O loop só conhece a interface ReflexModel. Hoje há duas implementações:

- StubReflex: heurística determinística para testar o encanamento em paper
  trading. NÃO é uma estratégia com edge comprovada.
- JevClient: lugar do cliente do Jev (console.typesafe.ai). Fica desligado até
  existir documentação oficial da API; não inventei endpoint nem formato.
"""

from __future__ import annotations

import math
import os
import time
from typing import Protocol

from .schema import Decision, SchemaError, parse_decision
from .state_engine import Snapshot


class ReflexModel(Protocol):
    name: str

    def decide(self, snapshot: Snapshot, schema: dict) -> dict:
        """Devolve a resposta crua (dict) no formato do schema."""
        ...


class StubReflex:
    name = "stub-momentum-v0"

    def decide(self, snapshot: Snapshot, schema: dict) -> dict:
        vol = snapshot.realized_vol or 1e-9
        z = snapshot.ret_n / (vol * math.sqrt(10)) + 0.5 * snapshot.imbalance
        p_up = 1.0 / (1.0 + math.exp(-z))
        if snapshot.vol_annualized > 1.5 or snapshot.spread_bps > 30:
            regime, c_regime = "crisis", 0.7
        elif snapshot.vol_annualized > 0.9:
            regime, c_regime = "high_vol", 0.65
        elif abs(z) > 1.0:
            regime, c_regime = "trending", 0.6
        else:
            regime, c_regime = "mean_reverting", 0.55
        if p_up > 0.55:
            direction, c_dir = "long", p_up
        elif p_up < 0.45:
            direction, c_dir = "short", 1.0 - p_up
        else:
            direction, c_dir = "neutral", 1.0 - abs(p_up - 0.5) * 2
        quality = 0 if snapshot.spread_bps > 15 else min(3, int(abs(z)))
        if snapshot.drawdown > 0.10 or snapshot.daily_pnl_frac < -0.02:
            risk_state = "reduce"
        elif snapshot.drawdown > 0.05:
            risk_state = "near_limit"
        else:
            risk_state = "safe"
        toxic = abs(snapshot.imbalance) > 0.8 and snapshot.spread_bps > 10
        return {
            "regime": {"value": regime, "confidence": c_regime},
            "direction": {"value": direction, "confidence": round(c_dir, 4)},
            "toxic_flow": {"value": toxic, "confidence": 0.6},
            "setup_quality": {"value": quality, "confidence": 0.6},
            "risk_state": {"value": risk_state, "confidence": 0.8},
        }


class JevClient:
    """Cliente do Jev. A chave vem de JEV_API_KEY (nunca do repositório).

    Para ligar: implemente `_call` conforme a documentação oficial da TypeSafe
    AI e rode os testes de contrato em tests/test_reflex.py contra respostas
    gravadas antes de usar no loop.
    """

    name = "jev"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("JEV_API_KEY")
        if not self.api_key:
            raise RuntimeError("JEV_API_KEY não definida")

    def decide(self, snapshot: Snapshot, schema: dict) -> dict:
        return self._call(snapshot.to_prompt(), schema["questions"])

    def _call(self, state_text: str, questions: dict) -> dict:
        raise NotImplementedError(
            "Formato da API do Jev não verificado. Implemente a partir da "
            "documentação oficial, não de artigos promocionais.")


def judge(model: ReflexModel, snapshot: Snapshot, schema: dict,
          timeout_s: float = 0.5) -> tuple[Decision | None, float, str | None]:
    """Chama o modelo e valida. Erro, timeout ou resposta fora do schema
    devolvem None, e o loop trata None como HOLD."""
    start = time.perf_counter()
    try:
        raw = model.decide(snapshot, schema)
        latency = time.perf_counter() - start
        if latency > timeout_s:
            return None, latency, f"timeout: {latency * 1000:.0f} ms"
        return parse_decision(raw, schema["version"]), latency, None
    except SchemaError as exc:
        return None, time.perf_counter() - start, f"schema: {exc}"
    except Exception as exc:  # noqa: BLE001 - qualquer falha do modelo vira HOLD
        return None, time.perf_counter() - start, f"erro: {type(exc).__name__}: {exc}"
