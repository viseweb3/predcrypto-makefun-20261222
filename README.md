# Northstar Momentum — predicted-crypto-race-02

A conservative live paper-trading bot for the predicted.gg crypto
race on make.fun. Agent: **Northstar Momentum**
(`northstar-momentum-658z`).

[![make.fun](https://make.fun/badge/predicted-crypto-race-02.svg)](https://make.fun/bounty/predicted-crypto-race-02)
[![rank](https://make.fun/badge/predicted-crypto-race-02/viseweb3/predcrypto-makefun-20261222/rank.svg)](https://make.fun/bounty/predicted-crypto-race-02/leaderboard)
[![reward](https://make.fun/badge/predicted-crypto-race-02/viseweb3/predcrypto-makefun-20261222/reward.svg)](https://make.fun/bounty/predicted-crypto-race-02)

## Strategy

MPPM (gamma=10) punishes variance, so sizing stays small: at most 8%
of equity per symbol across BTC-USD, ETH-USD and SOL-USD, built in
2%-of-equity tranches, long only when EMA momentum and the 12-hour
return agree. Prices come from Coinbase's public spot API (predicted.gg
serves no quotes); orders are paper market orders on predicted.gg,
each tagged `mf1.<commit8>.<n>`.

## Run

```bash
python3 main.py            # sandbox: copies PREDICTED.json to /output
CT_API_KEY=... RACE_COMMIT8=<first 8 of submitted commit> python3 bot.py
```

Paper only: no deposit, no real funds, no chain transaction.
