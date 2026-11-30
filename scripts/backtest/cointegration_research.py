"""Offline cointegration research on 4H bars exported from book_l1.

Export the bars from the Northflank Postgres UI with:

    COPY (
      SELECT extract(epoch FROM date_bin('4 hours', ts_sec, to_timestamp(0)))::bigint AS ts,
             symbol,
             (array_agg(ask ORDER BY ts_sec DESC))[1]::text AS ask
      FROM book_l1
      WHERE symbol IN ('XAUUSDT','XAGUSDT','XPTUSDT','XPDUSDT','OPUSDT','AVAXUSDT')
        AND ts_sec >= now() - interval '60 days'
      GROUP BY 1, 2
      ORDER BY 1, 2
    ) TO STDOUT WITH CSV HEADER;

Then: python cointegration_research.py bars.csv
"""

import argparse
import math
import os

import numpy as np
import pandas as pd

PAIRS = [
    ("XPT-XPD", "XPTUSDT", "XPDUSDT", 30),
    ("XAU-XAG", "XAUUSDT", "XAGUSDT", 60),
    ("XAG-XPT", "XAGUSDT", "XPTUSDT", 90),
    ("OP-AVAX", "OPUSDT", "AVAXUSDT", 90),
]
ADF_5PCT = -2.86


def adf_stat(residual: np.ndarray) -> float:
    """Simplified Engle-Granger ADF t-stat on residual with one lag and constant."""
    x = residual[:-1]
    y = residual[1:]
    if len(x) < 3:
        return math.nan
    X = np.column_stack([np.ones(len(x)), x])
    coeffs = np.linalg.lstsq(X, y, rcond=None)[0]
    err = y - X @ coeffs
    sigma2 = float(err @ err) / max(1, len(y) - 2)
    var_x = float(((x - x.mean()) ** 2).sum())
    if var_x == 0:
        return math.nan
    se = math.sqrt(sigma2 / var_x)
    return float((coeffs[1] - 1) / se) if se > 0 else math.nan


def diagnose(df: pd.DataFrame, a: str, b: str, lookback: int) -> dict:
    out = {"pair": f"{a}/{b}", "bars": 0, "reason": "insufficient data"}
    da = df[df["symbol"] == a].set_index("ts")["ask"]
    db = df[df["symbol"] == b].set_index("ts")["ask"]
    aligned = pd.concat([da, db], axis=1, keys=["a", "b"]).dropna().sort_index()
    if len(aligned) < lookback + 2:
        return out
    la, lb = np.log(aligned["a"].to_numpy()), np.log(aligned["b"].to_numpy())
    wa, wb = la[-lookback:], lb[-lookback:]
    ma, mb = wa.mean(), wb.mean()
    cov = float(((wa - ma) * (wb - mb)).sum())
    var_b = float(((wb - mb) ** 2).sum())
    var_a = float(((wa - ma) ** 2).sum())
    if var_b <= 0 or var_a <= 0:
        out["reason"] = "zero variance"
        return out
    beta = cov / var_b
    if beta <= 0:
        out["reason"] = "no positive hedge"
        return out
    alpha = ma - beta * mb
    residual = la - (alpha + beta * lb)
    stat = adf_stat(residual[-lookback:])
    ar1 = math.nan
    half_life = math.nan
    if len(residual[-lookback:]) > 3:
        x, y = residual[-lookback:-1], residual[-lookback + 1:]
        xv = x - x.mean()
        denom = float((xv**2).sum())
        if denom > 0:
            ar1 = float((xv * (y - y.mean())).sum() / denom)
            if 0 < ar1 < 1:
                half_life = -math.log(2) / math.log(ar1)
    avg, sd = residual[-lookback:].mean(), residual[-lookback:].std(ddof=1)
    z = (residual[-1] - avg) / sd if sd > 0 else math.nan
    out.update({
        "bars": len(aligned),
        "from": int(aligned.index[0]),
        "to": int(aligned.index[-1]),
        "beta": beta,
        "alpha": alpha,
        "corr": cov / math.sqrt(var_a * var_b),
        "residual": float(residual[-1]),
        "z": float(z),
        "ar1": ar1,
        "half_life": half_life,
        "adf": stat,
        "stationary": bool(stat < ADF_5PCT) if not math.isnan(stat) else False,
        "reason": "",
    })
    return out


def fmt(v, digits=4):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return "n/a"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", help="CSV exported from book_l1 with ts,symbol,ask")
    parser.add_argument("--output", default=os.path.join(os.path.dirname(__file__), "COINTEGRATION_RESEARCH.md"))
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    df["ts"] = pd.to_numeric(df["ts"], errors="coerce")
    df["ask"] = pd.to_numeric(df["ask"], errors="coerce")
    df = df.dropna(subset=["ts", "symbol", "ask"])
    df["ts"] = df["ts"].astype("int64")

    rows = [diagnose(df, a, b, lb) for _, a, b, lb in PAIRS]
    lines = [
        "# Cointegration research (exported Binance 4H bars)", "",
        "Rolling OLS residual of log(A) on log(B), simplified Engle-Granger ADF ",
        f"with 5% critical value {ADF_5PCT}. Half-life in 4H bars.", "",
        "| Pair | Bars | Beta | Corr | Residual | Z | AR1 | Half-life | ADF | Stationary |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['pair']} | {r['bars']} | {fmt(r.get('beta'))} | {fmt(r.get('corr'))} | "
            f"{fmt(r.get('residual'), 6)} | {fmt(r.get('z'))} | {fmt(r.get('ar1'))} | "
            f"{fmt(r.get('half_life'), 2)} | {fmt(r.get('adf'))} | "
            f"{'yes' if r.get('stationary') else 'no'} |"
        )
    lines += ["", "Reject rows with `reason != ''`; they do not have enough data for a test.", ""]
    with open(args.output, "w") as f:
        f.write("\n".join(lines))
    print("Report written to", args.output)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
