# Funding drag on pair positions (Binance funding history, 180d, $50/trade, 2bps slip)

Position convention matches backtest.py: +1 = long A / short B, -1 = short A / long B. Per held 4H bar: +1 -> `-N*fA + N*beta*fB`, -1 -> `+N*fA - N*beta*fB`. Funding series forward-filled onto bar timestamps (OP/AVAX fund 8-hourly).

| Pair | Trading net | Funding net | Funded bars | |Funding| / trading |
|---|---|---:|---:|---:|---:|
| XAUUSDT / SILVER_USDT | 4.35 | -0.2017 | 171 | 4.64% |
| XPTUSDT / XPDUSDT | 3.00 | -0.3016 | 172 | 10.05% |
| SILVER_USDT / XPTUSDT | 6.38 | -0.1061 | 140 | 1.66% |
| OPUSDT / AVAXUSDT | 5.65 | 0.0680 | 23 | 1.20% |

Reading: funding is a few percent of net PnL — small enough to leave out of strategy selection, but not exactly zero, and consistently negative (longs paid more than shorts received in this window). Re-run before live sizing; crypto funding regimes change faster than metals.
