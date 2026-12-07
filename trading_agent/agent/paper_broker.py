"""Corretora simulada. Nenhuma ordem sai daqui para uma exchange.

Preenche ordens a mercado varrendo o book, soma slippage extra e taxa, e cobra
funding sobre a posição aberta (sempre como custo, por conservadorismo).
"""

from __future__ import annotations

from dataclasses import dataclass

from .state_engine import OrderBook


@dataclass(frozen=True)
class CostModel:
    taker_fee_bps: float = 5.0  # taxa taker típica de perp; confira a da sua conta
    extra_slippage_bps: float = 2.0  # além da varredura do book
    funding_bps_per_8h: float = 1.0  # cobrado sempre, qualquer que seja o lado


@dataclass(frozen=True)
class Fill:
    ts_ms: int
    qty: float  # com sinal
    price: float  # preço médio já com slippage
    fee: float
    slippage_cost: float  # custo contra o mid


class PaperBroker:
    def __init__(self, starting_cash: float, costs: CostModel = CostModel()) -> None:
        self.cash = starting_cash
        self.position_qty = 0.0
        self.entry_price = 0.0
        self.costs = costs
        self.fees_paid = 0.0
        self.funding_paid = 0.0
        self.realized_pnl = 0.0

    def equity(self, mid: float) -> float:
        return self.cash + self.position_qty * mid

    def market_order(self, qty: float, book: OrderBook) -> Fill:
        if qty == 0:
            raise ValueError("ordem com quantidade zero")
        levels = book.asks if qty > 0 else book.bids
        remaining, notional = abs(qty), 0.0
        for level in levels:
            take = min(remaining, level.qty)
            notional += take * level.price
            remaining -= take
            if remaining <= 1e-15:
                break
        if remaining > 1e-15:  # book raso: o resto sai 1% pior que o último nível
            worst = levels[-1].price * (1.01 if qty > 0 else 0.99)
            notional += remaining * worst
        avg = notional / abs(qty)
        slip = self.costs.extra_slippage_bps / 1e4
        avg *= (1 + slip) if qty > 0 else (1 - slip)
        mid = (book.bids[0].price + book.asks[0].price) / 2
        fee = abs(qty) * avg * self.costs.taker_fee_bps / 1e4

        self._apply(qty, avg)
        self.cash -= qty * avg + fee
        self.fees_paid += fee
        return Fill(book.ts_ms, qty, avg, fee, abs(qty) * abs(avg - mid))

    def _apply(self, qty: float, price: float) -> None:
        pos = self.position_qty
        if pos == 0 or pos * qty > 0:  # abre ou aumenta
            new = pos + qty
            self.entry_price = (pos * self.entry_price + qty * price) / new
            self.position_qty = new
            return
        closed = min(abs(qty), abs(pos))  # reduz, zera ou inverte
        sign = 1 if pos > 0 else -1
        self.realized_pnl += closed * (price - self.entry_price) * sign
        new = pos + qty
        if abs(new) < 1e-15:
            self.position_qty, self.entry_price = 0.0, 0.0
        elif new * pos < 0:
            self.position_qty, self.entry_price = new, price
        else:
            self.position_qty = new

    def charge_funding(self, mid: float, seconds: float) -> float:
        cost = abs(self.position_qty) * mid * self.costs.funding_bps_per_8h / 1e4 \
            * seconds / (8 * 3600)
        self.cash -= cost
        self.funding_paid += cost
        return cost
