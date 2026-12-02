"""3-month forward simulation ($50/trade, fixed size, neutral-optimistic).

Method: for each leader, run the live config on current MEXC 180d bars,
extract completed-trade net PnLs, then Monte Carlo 20k paths: trade count
per path ~ Poisson(active_months * pace), PnLs resampled with replacement.
Pace = mean of MEXC-180d and Binance-365d monthly rates. Active months
adjusted for each pair's warm-up live date (horizon 2026-12-03 -> 2027-03-03).

Pairs are summed (near-independent: leg-disjoint + crypto). No compounding.
"""
import datetime
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest

CACHE = os.environ.get("BT_CACHE", "/tmp")
HORIZON_START = datetime.date(2026, 12, 3)
HORIZON_END = datetime.date.fromisoformat(os.environ.get("SIM_END", "2027-03-03"))
N_PATHS = 20000
SEED = 7
BANKROLL = 350.0       # operating balance the sim assumes
RATCHET_STEP = 25.0    # +$25 cumulative profit -> +$10 notional
RATCHET_UNIT = 10.0
RATCHET_CAP = 100.0

# a, b, lb, entry, live_date, binance_trades, binance_months
PAIRS = [
    ("XAU_USDT", "SILVER_USDT", 60, 2.0, datetime.date(2026, 12, 19), 16, 11.0),
    ("XPT_USDT", "XPD_USDT", 30, 2.2, datetime.date(2026, 12, 9), 19, 11.0),
    ("OP_USDT", "AVAX_USDT", 90, 2.4, datetime.date(2026, 12, 29), 22, 11.0),
]


def load(symbol):
    df = pd.read_csv(os.path.join(CACHE, f"{symbol}_180.csv"), index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index, utc=True)
    return df


def completed_trades(out):
    pos = out["position"].to_numpy()
    pnl = out["pnl"].to_numpy()
    trades, cur = [], None
    for i, p in enumerate(pos):
        if p != 0 and cur is None:
            cur = 0.0
        if cur is not None:
            cur += pnl[i]
            if p == 0:
                trades.append(cur)
                cur = None
    if cur is not None:  # still open at window end -> drop (unrealized)
        pass
    return np.array(trades)


def main():
    rng = np.random.default_rng(SEED)
    horizon_days = (HORIZON_END - HORIZON_START).days
    rows = []
    port_paths = np.zeros(N_PATHS)
    port_min = np.zeros(N_PATHS)
    port_prop = np.zeros(N_PATHS)    # proportional reinvest, equity-scaled
    port_prop_min = np.zeros(N_PATHS)
    port_rat = np.zeros(N_PATHS)     # ratchet up-only, cap $100
    port_rat_min = np.zeros(N_PATHS)
    for a, b, lb, entry, live, bin_n, bin_mo in PAIRS:
        da, db = load(a), load(b)
        idx = da.index.intersection(db.index).sort_values()
        out, s = backtest.backtest_zscore_mean_reversion(
            da.loc[idx], db.loc[idx], lookback=lb, entry_z=entry, exit_z=0.0,
            stop_z=3.5, notional_per_leg=50.0, require_reversion=True,
            fee_bps_per_leg=0.0, slippage_bps_per_leg=2.0)
        tr = completed_trades(out)
        mexc_pace = len(tr) / 6.0
        pace = (mexc_pace + bin_n / bin_mo) / 2.0
        active_mo = max(0.0, (HORIZON_END - max(HORIZON_START, live)).days / 30.44)
        lam = active_mo * pace
        counts = rng.poisson(lam, N_PATHS)
        paths = np.zeros(N_PATHS)
        mins = np.zeros(N_PATHS)
        ppaths = np.zeros(N_PATHS)   # proportional, per-pair equity slice
        pmins = np.zeros(N_PATHS)
        rpaths = np.zeros(N_PATHS)   # ratchet, per-pair slice
        rmins = np.zeros(N_PATHS)
        slice0 = BANKROLL / 3.0
        for i in range(N_PATHS):
            n = counts[i]
            if n and len(tr):
                samp = rng.choice(tr, size=n, replace=True)
                rng.shuffle(samp)
                paths[i] = samp.sum()
                mins[i] = np.minimum(0.0, np.cumsum(samp).min())
                eq = slice0
                cum = 0.0
                for t in samp:
                    scale = eq / slice0
                    g = t * scale
                    eq += g
                    cum = min(cum, eq - slice0)
                ppaths[i] = eq - slice0
                pmins[i] = cum
                eq, cum, level = slice0, 0.0, 50.0
                for t in samp:
                    g = t * level / 50.0
                    eq += g
                    cum = min(cum, eq - slice0)
                    while eq - slice0 >= (level - 50.0) / RATCHET_UNIT * RATCHET_STEP + RATCHET_STEP and level < RATCHET_CAP:
                        level += RATCHET_UNIT
                rpaths[i] = eq - slice0
                rmins[i] = cum
        port_paths += paths
        port_min += mins  # conservative: DDs overlap
        port_prop += ppaths
        port_prop_min += pmins
        port_rat += rpaths
        port_rat_min += rmins
        rows.append((f"{a}/{b}", len(tr), tr.mean() if len(tr) else 0.0,
                     tr.std(ddof=1) if len(tr) > 1 else 0.0, pace, active_mo,
                     paths.mean(), np.median(paths),
                     np.quantile(paths, 0.10), np.quantile(paths, 0.90),
                     (paths < 0).mean(), np.quantile(mins, 0.05)))
        r = rows[-1]
        print(f"{r[0]}: hist_trades={r[1]} avg/trade={r[2]:+.2f} sd={r[3]:.2f} "
              f"pace={r[4]:.2f}/mo active={r[5]:.1f}mo -> E={r[6]:+.2f} med={r[7]:+.2f} "
              f"p10={r[8]:+.2f} p90={r[9]:+.2f} P(loss)={r[10]:.0%} DD95={r[11]:+.2f}",
              flush=True)
    print(f"PORTFOLIO fixed: E={port_paths.mean():+.2f} med={np.median(port_paths):+.2f} "
          f"p10={np.quantile(port_paths, 0.10):+.2f} p90={np.quantile(port_paths, 0.90):+.2f} "
          f"P(loss)={(port_paths < 0).mean():.0%} DD95={np.quantile(port_min, 0.05):+.2f} "
          f"over {horizon_days}d", flush=True)
    for tag, pp, pm in (("proportional", port_prop, port_prop_min),
                        ("ratchet-cap100", port_rat, port_rat_min)):
        print(f"PORTFOLIO {tag}: E={pp.mean():+.2f} med={np.median(pp):+.2f} "
              f"p10={np.quantile(pp, 0.10):+.2f} p90={np.quantile(pp, 0.90):+.2f} "
              f"P(loss)={(pp < 0).mean():.0%} DD95={np.quantile(pm, 0.05):+.2f}", flush=True)
    lines = ["# 3-month forward simulation ($50/trade fixed, neutral-optimistic, 2026-12-03 -> 2027-03-03)",
             "", "Resampled completed-trade nets from MEXC 180d at live configs; counts ~ Poisson(active_months x pace), "
             "pace = mean of MEXC-180d and Binance-365d rates. 20k paths. No compounding, costs = 2bps slip (fees extra, small). "
             "Pairs summed (near-independent). Portfolio DD adds pair DDs (conservative overlap).",
             "", "| Pair | Hist trades | Avg/trade | Pace/mo | Active mo | E | Median | p10 | p90 | P(loss) | DD95 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]} | {r[2]:+.2f} | {r[4]:.2f} | {r[5]:.1f} | {r[6]:+.2f} | {r[7]:+.2f} | "
                     f"{r[8]:+.2f} | {r[9]:+.2f} | {r[10]:.0%} | {r[11]:+.2f} |")
    lines += [f"| **Portfolio** | | | | | **{port_paths.mean():+.2f}** | **{np.median(port_paths):+.2f}** | "
              f"**{np.quantile(port_paths, 0.10):+.2f}** | **{np.quantile(port_paths, 0.90):+.2f}** | "
              f"**{(port_paths < 0).mean():.0%}** | **{np.quantile(port_min, 0.05):+.2f}** |",
              f"| **Portfolio @50% haircut** | | | | | **{0.5 * port_paths.mean():+.2f}** | "
              f"**{0.5 * np.median(port_paths):+.2f}** | **{0.5 * np.quantile(port_paths, 0.10):+.2f}** | "
              f"**{0.5 * np.quantile(port_paths, 0.90):+.2f}** | — | **{0.5 * np.quantile(port_min, 0.05):+.2f}** |",
              f"| **Reinvest proportional** | | | | | **{port_prop.mean():+.2f}** | **{np.median(port_prop):+.2f}** | "
              f"**{np.quantile(port_prop, 0.10):+.2f}** | **{np.quantile(port_prop, 0.90):+.2f}** | "
              f"**{(port_prop < 0).mean():.0%}** | **{np.quantile(port_prop_min, 0.05):+.2f}** |",
              f"| **Reinvest ratchet $50->$100** | | | | | **{port_rat.mean():+.2f}** | **{np.median(port_rat):+.2f}** | "
              f"**{np.quantile(port_rat, 0.10):+.2f}** | **{np.quantile(port_rat, 0.90):+.2f}** | "
              f"**{(port_rat < 0).mean():.0%}** | **{np.quantile(port_rat_min, 0.05):+.2f}** |",
              "",
              "Caveats: OP/AVAX P(loss)=0% is a resampling artifact — its 2-trade MEXC history "
              "contains no losers, but Binance history (DD -12 on +18.8 net) proves they exist; "
              "treat the OP p10 as optimistic. The 50% haircut row is the low-medium-risk planning "
              "line: same sign profile, halved magnitude.",
              "", "Low-medium risk read: fund p95 running-DD x ~1.5 plus one full round of margin "
              f"(${50 * 2:.0f} x ~2 pairs in market) as operating balance; never add size before Dec-9/19/29 live dates.", ""]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SIM_3MO.md")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("written to", path)


if __name__ == "__main__":
    main()
