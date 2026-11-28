"""Schema de decisão tipado do Jev e a validação da resposta.

O schema só define PERGUNTAS. Nenhum limite de risco, tamanho ou threshold mora
aqui: isso fica em policy.py e risk.py. A revisão noturna pode reescrever o
texto das perguntas, mas não toca no código de risco.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

REGIMES = ("trending", "mean_reverting", "high_vol", "crisis")
DIRECTIONS = ("long", "short", "neutral")
RISK_STATES = ("safe", "near_limit", "reduce")

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"


class SchemaError(ValueError):
    """Resposta do modelo fora do schema. Tratada como HOLD pelo loop."""


@dataclass(frozen=True)
class Field:
    value: object
    confidence: float  # probabilidade calibrada do valor escolhido, 0 a 1


@dataclass(frozen=True)
class Decision:
    schema_version: str
    regime: Field
    direction: Field
    toxic_flow: Field
    setup_quality: Field
    risk_state: Field


def load_schema(version: str | None = None) -> dict:
    """Carrega o schema ativo (schemas/active.json aponta para a versão)."""
    if version is None:
        version = json.loads((SCHEMA_DIR / "active.json").read_text())["version"]
    return json.loads((SCHEMA_DIR / f"jev_schema_{version}.json").read_text())


def _field(raw: dict, name: str) -> tuple[object, float]:
    if name not in raw:
        raise SchemaError(f"campo ausente: {name}")
    item = raw[name]
    if not isinstance(item, dict) or "value" not in item or "confidence" not in item:
        raise SchemaError(f"campo {name} precisa de value e confidence")
    conf = item["confidence"]
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not 0.0 <= conf <= 1.0:
        raise SchemaError(f"confidence inválida em {name}: {conf!r}")
    return item["value"], float(conf)


def parse_decision(raw: dict, schema_version: str) -> Decision:
    """Valida a resposta crua. Qualquer coisa fora do tipo vira SchemaError."""
    regime, c_regime = _field(raw, "regime")
    if regime not in REGIMES:
        raise SchemaError(f"regime inválido: {regime!r}")
    direction, c_dir = _field(raw, "direction")
    if direction not in DIRECTIONS:
        raise SchemaError(f"direction inválida: {direction!r}")
    toxic, c_toxic = _field(raw, "toxic_flow")
    if not isinstance(toxic, bool):
        raise SchemaError(f"toxic_flow precisa ser bool: {toxic!r}")
    quality, c_quality = _field(raw, "setup_quality")
    if isinstance(quality, bool) or not isinstance(quality, int) or not 0 <= quality <= 3:
        raise SchemaError(f"setup_quality precisa ser inteiro de 0 a 3: {quality!r}")
    risk_state, c_risk = _field(raw, "risk_state")
    if risk_state not in RISK_STATES:
        raise SchemaError(f"risk_state inválido: {risk_state!r}")
    return Decision(
        schema_version=schema_version,
        regime=Field(regime, c_regime),
        direction=Field(direction, c_dir),
        toxic_flow=Field(toxic, c_toxic),
        setup_quality=Field(quality, c_quality),
        risk_state=Field(risk_state, c_risk),
    )
