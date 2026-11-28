"""Motor de estado determinístico.

Transforma o order book e o histórico de preços num snapshot numérico compacto.
Tudo é calculado aqui, em código. O modelo (Jev) só lê o resultado.

Regra causal: nenhum dado com timestamp posterior ao instante da decisão entra no
snapshot. Se entrar, o motor levanta LookaheadError em vez de seguir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

MAX_SNAPSHOT_TOKENS = 400


class LookaheadError(ValueError):
    """Um dado do futuro tentou entrar no snapshot."""


@dataclass(frozen=True)
class BookLevel:
    price: float
    qty: float


@dataclass(frozen=True)
class OrderBook:
    ts_ms: int
    bids: tuple[BookLevel, ...]  # ordenado do melhor (maior preço) para o pior
    asks: tuple[BookLevel, ...]  # ordenado do melhor (menor preço) para o pior

    def __post_init__(self) -> None:
        if not self.bids or not self.asks:
            raise ValueError("order book vazio de um dos lados")
        if self.bids[0].price >= self.asks[0].price:
            raise ValueError("book cruzado: melhor bid >= melhor ask")


@dataclass(frozen=True)
class Bar:
    close_ts_ms: int  # instante em que o candle FECHOU
    close: float


@dataclass(frozen=True)
class PortfolioView:
    position_qty: float
    equity: float
    peak_equity: float
    day_start_equity: float


@dataclass(frozen=True)
class Snapshot:
    decision_ts_ms: int
    symbol: str
    mid: float
    spread_bps: float
    imbalance: float  # -1 (só ofertas de venda) a +1 (só ofertas de compra)
    ret_1: float  # retorno log do último candle
    ret_n: float  # retorno log acumulado na janela
    realized_vol: float  # desvio padrão dos retornos log por candle
    vol_annualized: float
    inventory_qty: float
    inventory_notional_frac: float  # posição / equity, com sinal
    drawdown: float  # 0 a 1, a partir do pico de equity
    daily_pnl_frac: float
    extras: dict[str, float] = field(default_factory=dict)

    def to_prompt(self) -> str:
        """Texto compacto e estável que é a ÚNICA entrada do Jev."""
        parts = [
            f"t={self.decision_ts_ms}",
            f"sym={self.symbol}",
            f"mid={self.mid:.6g}",
            f"spread_bps={self.spread_bps:.2f}",
            f"imb={self.imbalance:+.3f}",
            f"ret1={self.ret_1:+.5f}",
            f"retN={self.ret_n:+.5f}",
            f"rvol={self.realized_vol:.5f}",
            f"vol_ann={self.vol_annualized:.3f}",
            f"inv_frac={self.inventory_notional_frac:+.3f}",
            f"dd={self.drawdown:.4f}",
            f"day_pnl={self.daily_pnl_frac:+.4f}",
        ]
        parts += [f"{k}={v:.6g}" for k, v in sorted(self.extras.items())]
        text = " ".join(parts)
        if estimate_tokens(text) > MAX_SNAPSHOT_TOKENS:
            raise ValueError("snapshot passou do limite de tokens")
        return text


def estimate_tokens(text: str) -> int:
    """Estimativa conservadora: ~3 caracteres por token para texto numérico."""
    return math.ceil(len(text) / 3)


class StateEngine:
    def __init__(self, symbol: str, bar_seconds: int, depth_levels: int = 10,
                 vol_window: int = 30) -> None:
        if vol_window < 2:
            raise ValueError("vol_window precisa ser >= 2")
        self.symbol = symbol
        self.bar_seconds = bar_seconds
        self.depth_levels = depth_levels
        self.vol_window = vol_window

    def build(self, decision_ts_ms: int, book: OrderBook, bars: list[Bar],
              portfolio: PortfolioView,
              extras: dict[str, tuple[int, float]] | None = None) -> Snapshot:
        """Monta o snapshot. `extras` mapeia nome -> (timestamp_ms, valor), por
        exemplo funding ou open interest, e também passa pela checagem causal."""
        if book.ts_ms > decision_ts_ms:
            raise LookaheadError(f"book em {book.ts_ms} > decisão em {decision_ts_ms}")
        for bar in bars:
            if bar.close_ts_ms > decision_ts_ms:
                raise LookaheadError(
                    f"candle fechou em {bar.close_ts_ms} > decisão em {decision_ts_ms}")
        clean_extras: dict[str, float] = {}
        for name, (ts, value) in (extras or {}).items():
            if ts > decision_ts_ms:
                raise LookaheadError(f"campo {name} em {ts} > decisão em {decision_ts_ms}")
            clean_extras[name] = float(value)

        best_bid, best_ask = book.bids[0].price, book.asks[0].price
        mid = (best_bid + best_ask) / 2.0
        spread_bps = (best_ask - best_bid) / mid * 1e4

        bid_qty = sum(level.qty for level in book.bids[: self.depth_levels])
        ask_qty = sum(level.qty for level in book.asks[: self.depth_levels])
        total = bid_qty + ask_qty
        imbalance = (bid_qty - ask_qty) / total if total > 0 else 0.0

        closes = [b.close for b in sorted(bars, key=lambda b: b.close_ts_ms)]
        closes = closes[-(self.vol_window + 1):]
        rets = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
        ret_1 = rets[-1] if rets else 0.0
        ret_n = sum(rets)
        realized_vol = _stdev(rets)
        bars_per_year = 365 * 24 * 3600 / self.bar_seconds
        vol_ann = realized_vol * math.sqrt(bars_per_year)

        equity = portfolio.equity
        inv_frac = portfolio.position_qty * mid / equity if equity > 0 else 0.0
        peak = max(portfolio.peak_equity, equity)
        drawdown = 1.0 - equity / peak if peak > 0 else 0.0
        day_pnl = (equity / portfolio.day_start_equity - 1.0
                   if portfolio.day_start_equity > 0 else 0.0)

        return Snapshot(
            decision_ts_ms=decision_ts_ms, symbol=self.symbol, mid=mid,
            spread_bps=spread_bps, imbalance=imbalance, ret_1=ret_1, ret_n=ret_n,
            realized_vol=realized_vol, vol_annualized=vol_ann,
            inventory_qty=portfolio.position_qty, inventory_notional_frac=inv_frac,
            drawdown=max(0.0, drawdown), daily_pnl_frac=day_pnl, extras=clean_extras,
        )


def _stdev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))
