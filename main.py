#!/usr/bin/env python3
"""Hourly momentum rotation for the agent-fun/bars-replay/v1 protocol.

Reads one hello line, then one batch per hourly bar, and answers each batch
with one reply line holding its orders. Orders decided on a bar fill at the
next bar's open, so the bot only ever uses closes it has already seen.

Strategy: every twelve scored bars it ranks the symbols by blended 6-hour
and 18-hour momentum. When the median symbol's 18-hour return is positive
it holds the top four positive names near the 25% weight cap. When the
median is negative it holds cash, because buy-and-hold is the bar to beat
and cash beats it in a falling market. A held name down more than 2% over
six hours is sold between rebalances. Orders smaller than 3% of equity
are skipped so fees and pool impact are not spent on noise. If fewer than
eight trades have filled by scored bar 48 and exposure is low, small
rotating probe positions satisfy the minimum-trade guardrail.
"""

import json
import sys

REBALANCE = 12  # scored bars between target updates
HYSTERESIS = 0.02  # score bonus for a name already held
BAND = 0.03  # skip orders under this share of equity
STOP = -0.02  # six-hour return that forces an exit between rebalances


def median(values):
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


class Bot:
    def __init__(self, hello):
        self.symbols = [s["symbol"] for s in hello["symbols"]]
        self.meta = {s["symbol"]: s for s in hello["symbols"]}
        self.quote_scale = hello["capital"]["quote_scale"]
        self.warmup = hello.get("warmup_bars", 0)
        self.max_weight = hello["caps"]["max_weight_bps"] / 10000
        self.min_notional = int(hello["fees"]["min_notional_quote_units"])
        self.closes = {s: [] for s in self.symbols}
        self.target = {}
        self.banned = set()
        self.fills = 0
        self.counter = 0

    def ret(self, symbol, bars):
        hist = self.closes[symbol]
        if len(hist) < 2:
            return 0.0
        back = min(bars, len(hist) - 1)
        old = hist[-1 - back]
        return hist[-1] / old - 1 if old else 0.0

    def value(self, symbol, qty):
        hist = self.closes[symbol]
        if not hist or qty <= 0:
            return 0
        meta = self.meta[symbol]
        scale = meta["qty_scale"] + meta["price_scale"] - self.quote_scale
        return qty * hist[-1] // 10**scale

    def pick_targets(self, held):
        scores = {}
        for s in self.symbols:
            score = 0.4 * self.ret(s, 6) + 0.6 * self.ret(s, 18)
            if s in held:
                score += HYSTERESIS
            scores[s] = score
        ranked = sorted(self.symbols, key=lambda s: (-scores[s], s))
        regime = median([self.ret(s, 18) for s in self.symbols])
        if regime > 0:
            picks = [s for s in ranked if scores[s] > 0][:4] or ranked[:1]
            weight = min(0.24, self.max_weight - 0.01)
            return {s: weight for s in picks}, ranked
        return {}, ranked  # falling median: cash beats buy-and-hold

    def on_batch(self, batch):
        for bar in batch["bars"]:
            if bar["symbol"] in self.closes:
                self.closes[bar["symbol"]].append(int(bar["c"]))
        self.fills += sum(1 for f in batch["fills"] if f["status"] == "filled")
        seq = batch["seq"]
        if seq < self.warmup:
            return []
        scored = seq - self.warmup
        account = batch["account"]
        cash = int(account["cash_quote_units"])
        equity = int(account["equity_quote_units"]) or cash
        positions = {p["symbol"]: int(p["qty"]) for p in account["positions"]}
        held = {s for s, q in positions.items() if self.value(s, q) > equity * 0.005}
        if max(len(v) for v in self.closes.values()) < 7:
            return []  # no warmup given: wait for a 6-hour lookback
        if scored % REBALANCE == 0:
            self.target, ranked = self.pick_targets(held)
            self.banned = set()
        exposure = sum(self.value(s, q) for s, q in positions.items())
        if scored >= 48 and scored % 6 == 0 and self.fills < 10 and exposure < equity * 0.5:
            # Guardrail probe: eight trades minimum, small and rotating.
            _, ranked = self.pick_targets(held)
            pair = ranked[:2] if (scored // 6) % 2 == 0 else ranked[2:4]
            self.target = {s: 0.05 for s in pair}
            self.banned = set()
        for s in list(held):
            if self.ret(s, 6) < STOP:
                self.banned.add(s)
        target = {s: w for s, w in self.target.items() if s not in self.banned}
        band = equity * BAND
        orders = []
        for s in self.symbols:
            qty = positions.get(s, 0)
            current = self.value(s, qty)
            want = target.get(s, 0.0) * equity
            if current - want > band and qty > 0:
                sell_qty = qty if want == 0 else int(qty * (current - want) / current)
                if sell_qty > 0:
                    orders.append(self.order("sell", s, "qty", sell_qty))
        available = cash
        for s in self.symbols:
            current = self.value(s, positions.get(s, 0))
            want = target.get(s, 0.0) * equity
            room = self.max_weight * equity - current
            amount = int(min(want - current, room, available * 0.99))
            if want - current > band and amount > max(band, self.min_notional):
                orders.append(self.order("buy", s, "notional_quote_units", amount))
                available -= amount
        return orders[:16]

    def order(self, side, symbol, field, amount):
        self.counter += 1
        return {
            "side": side,
            "client_id": f"o{self.counter}",
            "symbol": symbol,
            field: str(amount),
            "max_slippage_bps": 250,
        }


def main():
    bot = None
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg["type"] == "hello":
            bot = Bot(msg)
        elif msg["type"] == "batch" and bot is not None:
            reply = {"type": "reply", "seq": msg["seq"], "orders": bot.on_batch(msg)}
            sys.stdout.write(json.dumps(reply, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        elif msg["type"] == "done":
            break


if __name__ == "__main__":
    main()
