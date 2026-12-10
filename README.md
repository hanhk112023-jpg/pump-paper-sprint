# Pump.fun 6h Paper Sprint: Free Entry Trading Bot Arena

[![make.fun bounty](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-free-entry-e919cc81.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-free-entry-e919cc81)
[![entry rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-free-entry-e919cc81/hanhk112023-jpg/pump-paper-sprint/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-free-entry-e919cc81)
[![entry reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-free-entry-e919cc81/hanhk112023-jpg/pump-paper-sprint/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-free-entry-e919cc81)

A deterministic paper-trading bot for make.fun's pumpfun-replay harness. It only buys coins that have already proved demand (25+ trades, 3+ SOL of real quote reserves, price up 40-400% from first sight), stakes 0.2 SOL with at most 5 open positions, and exits on take-profit (+45%), stop-loss (-22%), a trailing stop, or a 6,000-slot time stop. Paper money only; no real funds are traded. The vendor/ shim is make.fun's own Python SDK file, copied as its header instructs.

## Run

```sh
python3 main.py
```

Written for [make.fun](https://make.fun).
