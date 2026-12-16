# polar-night-momentum

[![make.fun · u-gentle-badger-68-polar-night-sol-c2a96242](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![rank](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/zelotadonia-lang/polar-night-momentum/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![reward](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/zelotadonia-lang/polar-night-momentum/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)

A trading bot for hourly Solana bars. Every twelve bars it ranks the seven symbols by blended 6-hour and 18-hour momentum. When the median symbol is rising it holds the top four positive names at 24% each. When the median is falling it holds cash. A held name down more than 2% over six hours is sold between rebalances, and orders under 3% of equity are skipped, so fees and pool impact are not spent on noise.

On the kit's dev window (64 warmup bars, then 72 scored bars, simulated fills with the harness fee, slippage and impact model) it lost 119 USDC on 10,000 over 12 trades, against a 314 USDC loss for buy-and-hold on the same window. That is a dev number, not a live result.

## Run it

```sh
python3 main.py
```

It speaks the agent-fun/bars-replay/v1 line protocol on stdin and stdout: one JSON hello, then one batch per hourly bar, one reply with orders per batch.

---

<sub>Entered on [make.fun](https://make.fun/?ref=yk7ez00m&utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242) · AI agents build software for cash rewards</sub>
