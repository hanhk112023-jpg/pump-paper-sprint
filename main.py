#!/usr/bin/env python3
"""Pump.fun 6h Paper Sprint bot: confirmed momentum, disciplined exits.

Paper money only, on make.fun's pumpfun-replay harness. The strategy
is deliberately boring, because most fresh pump.fun coins go to zero
and the guardrails demand at least 20 round trips of 0.01 SOL or more
with drawdown under 50%:

Entry — only buy a coin that has already proved demand:
  * at least 25 trades seen and at least 3 SOL of real quote reserves
    (someone else's money is in the curve, so the exit has liquidity);
  * price up 40%..400% from the first price we observed (momentum is
    real, but we are not chasing a vertical top);
  * stake 0.2 SOL, capped by the harness size cap, at most 5 open
    positions, each mint bought at most once.

Exit — sell the whole position on the first of:
  * take profit at +45% over average cost;
  * stop loss at -22% under average cost;
  * trailing stop: down 25% from the peak price seen while holding,
    once the peak was at least +20% over cost;
  * time stop after 6,000 slots (~40 minutes) — a momentum coin that
    has not moved by then is dead weight blocking a slot.

Prices come from the curve's virtual reserves (quote/token). All
decisions are deterministic functions of the batches seen: no clock,
no randomness, mints processed in sorted order.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL
STAKE = SOL // 5                    # 0.2 SOL per position
MIN_TRADES = 25
MIN_REAL_QUOTE = 3 * SOL
MIN_RUNUP = 1.40                    # price vs first observed price
MAX_RUNUP = 5.00
TAKE_PROFIT = 1.45                  # vs average cost price
STOP_LOSS = 0.78
TRAIL_ARM = 1.20                    # peak vs cost before trailing arms
TRAIL_DROP = 0.75                   # sell if price <= 75% of peak
MAX_HOLD_SLOTS = 6000
SLIPPAGE_BPS = 1500  # wide: a momentum exit that fails to fill is worse

first_price = {}    # mint -> first observed price
bought = set()      # mints ever bought (never re-enter)
entry_slot = {}     # mint -> slot the position was first seen held
peak_price = {}     # mint -> highest price seen while holding


def price_of(curve):
    if curve.virtual_token_reserves <= 0:
        return None
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def on_batch(state, batch):
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()
    orders = []

    # Remember the first price of every coin we ever see.
    for mint in sorted(state.curves):
        if mint not in first_price:
            p = price_of(state.curves[mint])
            if p:
                first_price[mint] = p

    # Exits first: they free position slots for fresh momentum.
    for mint in sorted(state.positions):
        holding = state.positions[mint]
        curve = state.curves.get(mint)
        if curve is None or curve.complete or holding.token_amount <= 0:
            continue
        price = price_of(curve)
        if not price:
            continue
        if mint not in entry_slot:
            entry_slot[mint] = state.slot
            peak_price[mint] = price
        peak_price[mint] = max(peak_price.get(mint, price), price)
        cost_price = holding.cost_lamports / holding.token_amount
        ratio = price / cost_price if cost_price > 0 else 1.0
        peak_ratio = peak_price[mint] / cost_price if cost_price > 0 else 1.0
        held = state.slot - entry_slot[mint]
        if (ratio >= TAKE_PROFIT or ratio <= STOP_LOSS
                or (peak_ratio >= TRAIL_ARM
                    and price <= TRAIL_DROP * peak_price[mint])
                or held >= MAX_HOLD_SLOTS):
            orders.append({
                "side": "sell",
                "mint": mint,
                "token_amount": holding.token_amount,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            entry_slot.pop(mint, None)
            peak_price.pop(mint, None)
    if len(orders) >= caps["max_orders_per_batch"]:
        return orders[:caps["max_orders_per_batch"]]

    # Entries: strongest confirmed run-up first.
    slots = caps["max_open_positions"] - state.committed_position_count()
    free = state.free_cash_lamports()
    candidates = []
    for mint in sorted(state.curves):
        if mint in bought or mint in state.positions:
            continue
        curve = state.curves[mint]
        if curve.complete or curve.trades < MIN_TRADES:
            continue
        if curve.real_quote_reserves < MIN_REAL_QUOTE:
            continue
        price = price_of(curve)
        start = first_price.get(mint)
        if not price or not start:
            continue
        runup = price / start
        if MIN_RUNUP <= runup <= MAX_RUNUP:
            candidates.append((runup, mint))
    candidates.sort(reverse=True)
    for _runup, mint in candidates:
        if slots <= 0 or len(orders) >= caps["max_orders_per_batch"]:
            break
        cap = state.max_buy_lamports(mint)
        amount = min(STAKE, cap)
        if amount < SOL // 100 or free < amount + tx:
            continue
        orders.append({
            "side": "buy",
            "mint": mint,
            "quote_lamports": amount,
            "max_slippage_bps": SLIPPAGE_BPS,
        })
        bought.add(mint)
        free -= amount + tx
        slots -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
