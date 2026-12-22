"""Northstar Momentum: a conservative live paper-trading bot for
predicted-crypto-race-02 on predicted.gg.

Design notes
------------
The race is scored by annualized MPPM with gamma=10, which punishes
variance hard: a steady small gain beats a coin-flip moonshot, and a
liquidation scores -100. So this bot keeps gross exposure low, spreads
it over BTC/ETH/SOL, and only leans in when short-term momentum agrees
with the hourly trend. Positions are built in small tranches, which
also guarantees the >=10 window fills gate without churn for its own
sake, and every order is tagged mf1.<commit8>.<n> for repo-to-tape
attribution (>=80% tagged gate; the resting bind order is untagged,
so we place far more than four tagged orders).

Prices come from Coinbase public spot API because predicted.gg
serves no quotes by design. Orders are market orders on predicted.gg
paper markets; no real funds, no chain transaction.
"""

import json
import os
import time
import urllib.request
from pathlib import Path

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
KEY = os.environ["CT_API_KEY"]
COMMIT8 = os.environ["RACE_COMMIT8"]
SYMBOLS = ["BTC-USD", "ETH-USD", "SOL-USD"]
COINBASE = {"BTC-USD": "BTC-USD", "ETH-USD": "ETH-USD", "SOL-USD": "SOL-USD"}
# Per-symbol target cap as a fraction of equity. Three symbols at 8%
# caps gross exposure near 24% even when every signal is long.
MAX_FRAC = 0.08
TRANCHE_FRAC = 0.02          # build each position in 2%-of-equity slices
POLL_SEC = int(os.environ.get("POLL_SEC", "180"))
STATE = Path(os.environ.get("BOT_STATE", "bot-state.json"))


def api(path, payload=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "authorization": "Bearer " + KEY,
            "content-type": "application/json",
            "user-agent": "Mozilla/5.0",
        },
        method="POST" if payload is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def spot(symbol):
    url = f"https://api.exchange.coinbase.com/products/{COINBASE[symbol]}/ticker"
    req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return float(json.loads(resp.read())["price"])


def hourly_closes(symbol, limit=48):
    # Coinbase candles: [time, low, high, open, close, volume], newest first.
    url = (f"https://api.exchange.coinbase.com/products/{COINBASE[symbol]}"
           f"/candles?granularity=3600")
    req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        rows = json.loads(resp.read())
    closes = [float(r[4]) for r in reversed(rows)]
    return closes[-limit:]


def ema(values, span):
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out = v * k + out * (1 - k)
    return out


def momentum_score(closes):
    """Blend of EMA spread and 12h return, squashed to roughly [-1, 1]."""
    fast, slow = ema(closes, 6), ema(closes, 24)
    spread = (fast - slow) / slow
    ret12 = closes[-1] / closes[-13] - 1 if len(closes) > 13 else 0.0
    raw = spread * 40 + ret12 * 6
    return max(-1.0, min(1.0, raw))


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"seq": 0, "fills": 0}


def save_state(state):
    STATE.write_text(json.dumps(state))


def place(state, symbol, side, qty):
    state["seq"] += 1
    order = {
        "client_order_id": f"mf1.{COMMIT8}.{state['seq']}",
        "symbol": symbol,
        "asset_class": "crypto",
        "side": side,
        "type": "market",
        "qty": f"{qty:.8f}".rstrip("0").rstrip("."),
        "time_in_force": "gtc",
    }
    result = api("/v1/orders", order)
    save_state(state)
    print(time.strftime("%H:%M:%S"), side, symbol, order["qty"],
          result.get("order", {}).get("status"), flush=True)
    return result


def tick(state):
    account = api("/v1/account")
    equity = float(account["equity"])
    positions = {p["symbol"]: float(p["qty"])
                 for p in api("/v1/positions").get("items", [])}
    for symbol in SYMBOLS:
        price = spot(symbol)
        score = momentum_score(hourly_closes(symbol))
        # Baseline long exposure (drift is positive and cash scores
        # exactly par), scaled up with conviction, cut only on a
        # strongly negative score.
        if score <= -0.6:
            target_frac = 0.0
        else:
            target_frac = MAX_FRAC * (0.35 + 0.65 * max(score, 0.0))
        held_value = positions.get(symbol, 0.0) * price
        target_value = equity * target_frac
        delta = target_value - held_value
        tranche = equity * TRANCHE_FRAC
        if delta > tranche * 0.5:
            place(state, symbol, "buy", min(delta, tranche) / price)
        elif delta < -tranche * 0.5 and held_value > 0:
            sell_value = min(-delta, tranche, held_value)
            place(state, symbol, "sell", sell_value / price)
        else:
            print(time.strftime("%H:%M:%S"), symbol,
                  f"score={score:.2f} held=${held_value:.0f} "
                  f"target=${target_value:.0f}", flush=True)


def main():
    state = load_state()
    print("Northstar Momentum live, commit8", COMMIT8, flush=True)
    while True:
        try:
            tick(state)
        except Exception as exc:  # keep the bot alive through API hiccups
            print("tick error:", exc, flush=True)
        if os.environ.get("ONCE") == "1":
            break
        time.sleep(POLL_SEC)


if __name__ == "__main__":
    main()
