"""Camada de risco determinística. O modelo nunca chega aqui.

Nenhum campo do Decision é lido nesta camada: ela só vê o portfólio, o preço e a
ordem proposta. Todo limite é constante de código ou config do operador.
Checada antes de CADA ordem, inclusive ordens de redução.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RiskLimits:
    max_drawdown: float = 0.15
    max_daily_loss: float = 0.03
    max_position_frac: float = 0.25  # |posição| / equity
    max_order_frac: float = 0.10  # notional de uma ordem / equity
    max_spread_bps: float = 25.0

    def __post_init__(self) -> None:
        if not 0 < self.max_drawdown <= 0.15:
            raise ValueError("max_drawdown precisa estar em (0, 0.15]")
        if not 0 < self.max_daily_loss < self.max_drawdown:
            raise ValueError("max_daily_loss precisa ser > 0 e < max_drawdown")
        if not 0 < self.max_position_frac <= 1:
            raise ValueError("max_position_frac precisa estar em (0, 1]")


class KillSwitch:
    """Interruptor persistido em disco. Uma vez disparado, só o operador
    rearma, apagando o arquivo. Reiniciar o processo não destrava."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @property
    def tripped(self) -> bool:
        return self.path.exists()

    def trip(self, reason: str) -> None:
        if not self.tripped:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({"reason": reason, "ts": time.time()}))

    def reason(self) -> str | None:
        if not self.tripped:
            return None
        try:
            return json.loads(self.path.read_text()).get("reason")
        except (OSError, json.JSONDecodeError):
            return "kill switch (arquivo ilegível)"


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    qty: float  # quantidade com sinal, já cortada aos limites
    reason: str


class RiskManager:
    def __init__(self, limits: RiskLimits, kill_switch: KillSwitch) -> None:
        self.limits = limits
        self.kill = kill_switch

    def check_portfolio(self, equity: float, peak_equity: float,
                        day_start_equity: float) -> None:
        """Dispara o kill switch quando drawdown ou perda diária estouram."""
        if equity <= 0:
            self.kill.trip("equity <= 0")
            return
        dd = 1.0 - equity / max(peak_equity, equity)
        if dd >= self.limits.max_drawdown:
            self.kill.trip(f"drawdown {dd:.2%} >= {self.limits.max_drawdown:.0%}")
        day_loss = 1.0 - equity / day_start_equity
        if day_loss >= self.limits.max_daily_loss:
            self.kill.trip(f"perda diária {day_loss:.2%} >= {self.limits.max_daily_loss:.0%}")

    def check_order(self, desired_qty: float, position_qty: float, price: float,
                    equity: float, spread_bps: float) -> Verdict:
        if desired_qty == 0:
            return Verdict(False, 0.0, "quantidade zero")
        reduces = position_qty != 0 and (desired_qty * position_qty < 0) \
            and abs(desired_qty) <= abs(position_qty)
        if self.kill.tripped:
            # Kill switch: nada que aumente risco passa. Zerar continua permitido,
            # para a posição não ficar presa aberta durante a queda.
            if reduces:
                return Verdict(True, desired_qty, f"kill switch, só redução: {self.kill.reason()}")
            return Verdict(False, 0.0, f"kill switch: {self.kill.reason()}")
        if reduces:
            return Verdict(True, desired_qty, "redução")
        if price <= 0 or equity <= 0:
            return Verdict(False, 0.0, "preço ou equity inválido")
        if spread_bps > self.limits.max_spread_bps:
            return Verdict(False, 0.0, f"spread {spread_bps:.1f} bps acima do limite")

        qty = desired_qty
        max_order_qty = self.limits.max_order_frac * equity / price
        if abs(qty) > max_order_qty:
            qty = max_order_qty if qty > 0 else -max_order_qty

        max_pos_qty = self.limits.max_position_frac * equity / price
        new_pos = position_qty + qty
        if abs(new_pos) > max_pos_qty:
            capped = max_pos_qty if new_pos > 0 else -max_pos_qty
            qty = capped - position_qty
            if qty == 0 or qty * desired_qty < 0:
                return Verdict(False, 0.0, "posição já no limite")
        return Verdict(True, qty, "ok" if qty == desired_qty else "cortada ao limite")
