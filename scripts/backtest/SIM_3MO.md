# 3-month forward simulation ($50/trade fixed, neutral-optimistic, 2026-12-03 -> 2027-03-03)

Resampled completed-trade nets from MEXC 180d at live configs; counts ~ Poisson(active_months x pace), pace = mean of MEXC-180d and Binance-365d rates. 20k paths. No compounding, costs = 2bps slip (fees extra, small). Pairs summed (near-independent). Portfolio DD adds pair DDs (conservative overlap).

| Pair | Hist trades | Avg/trade | Pace/mo | Active mo | E | Median | p10 | p90 | P(loss) | DD95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XAU_USDT/SILVER_USDT | 14 | +0.29 | 1.89 | 2.4 | +1.33 | +1.32 | -0.31 | +3.00 | 14% | -1.29 |
| XPT_USDT/XPD_USDT | 9 | +0.47 | 1.61 | 2.8 | +2.12 | +1.97 | -0.70 | +5.12 | 16% | -2.10 |
| OP_USDT/AVAX_USDT | 2 | +5.78 | 1.17 | 2.1 | +14.23 | +11.56 | +2.99 | +28.72 | 0% | +0.00 |
| **Portfolio** | | | | | **+17.68** | **+16.26** | **+5.16** | **+31.73** | **1%** | **-2.79** |
| **Portfolio @50% haircut** | | | | | **+8.84** | **+8.13** | **+2.58** | **+15.86** | — | **-1.39** |

Caveats: OP/AVAX P(loss)=0% is a resampling artifact — its 2-trade MEXC history contains no losers, but Binance history (DD -12 on +18.8 net) proves they exist; treat the OP p10 as optimistic. The 50% haircut row is the low-medium-risk planning line: same sign profile, halved magnitude.

Low-medium risk read: fund p95 running-DD x ~1.5 plus one full round of margin ($100 x ~2 pairs in market) as operating balance; never add size before Dec-9/19/29 live dates.
