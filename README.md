# BTC Scalp Bot — Decisive Breakout

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/khaliefk/btc-race-4h-20261129-1500/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/khaliefk/btc-race-4h-20261129-1500/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

A BTC scalp bot for the make.fun 4-hour race. Python 3.13, standard library only.

Strategy: buy only decisive breakouts in a volatile, rising market (EMA(8) > EMA(13), 20-bar volatility >= 3 bps, close clears the 15-bar high by >= 10 bps), then ride with a 25 bps trailing stop and 40 bps take-profit. Full cash per trade.

Dev grade: net PnL +$6.89, 6 trades, max drawdown 0.58%, deterministic.
