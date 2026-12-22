"""Stage 4: build the confirmation stream-pairs (confirmation_protocol.json v2 + amendment A1).

Raw files under data/raw/confirmation/<source>/ (untrusted downloads; read only as data).
Each stream gets two model pairs: A = LogisticRegression vs HistGradientBoosting, both on the first 30%;
B = HistGradientBoosting on the first 15% vs on the first 30%. Replay = last 50% in time order, contiguous
episodes of T = 2000 (at most 20). Writes data/confirmation_losses/<stream>__<pair>.npz and stats.json,
including an entry for every stream that could not be built.

    .venv/bin/python -I scripts/harmbudget/riskbudget/build_confirmation.py
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data/raw/confirmation"
OUT = Path(os.environ.get("CONF_OUT", ROOT / "data/confirmation_losses"))  # CONF_OUT: rebuild elsewhere to check reproducibility
T_EP, MAX_EPS, MAX_ROWS = 2000, 20, 400_000
SEPARATE_PREP_B = os.environ.get("CONF_SEPARATE_PREP_B") == "1"


def thin(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    m = max(1, math.ceil(len(df) / MAX_ROWS))
    return df.iloc[::m].reset_index(drop=True), m


def cal(df, ts):
    df["hour"], df["weekday"] = ts.dt.hour.to_numpy(), ts.dt.weekday.to_numpy()
    return df


# ---------------------------------------------------------------- loaders -> (X, y, cat cols, text col or None, delay, meta)
def steel():
    d = pd.read_csv(RAW / "steel/Steel_industry_data.csv", encoding="utf-8-sig")
    ts = pd.to_datetime(d.pop("date"), format="%d/%m/%Y %H:%M")
    d = d.iloc[np.argsort(ts.to_numpy(), kind="stable")].reset_index(drop=True)
    ts = ts.sort_values(kind="stable").reset_index(drop=True)
    y = (d.pop("Load_Type") == "Light_Load").astype(int).to_numpy()
    return cal(d, ts), y, ["WeekStatus", "Day_of_week"], None, 96, {}


def metropt3():
    d = pd.read_csv(RAW / "metropt3/MetroPT3(AirCompressor).csv", index_col=0)
    d["timestamp"] = pd.to_datetime(d["timestamp"])
    d = d.set_index("timestamp").sort_index().resample("10min").mean().dropna().reset_index()
    ts = d.pop("timestamp")
    oil = d.pop("Oil_temperature").to_numpy()
    thr = float(np.median(oil[: int(0.3 * len(oil))]))
    return cal(d, ts), (oil > thr).astype(int), [], None, 144, {"threshold": thr}


def ctu(scn):
    def f():
        d = pd.read_csv(RAW / f"ctu13/botnet{scn}.binetflow")
        d["StartTime"] = pd.to_datetime(d["StartTime"], format="%Y/%m/%d %H:%M:%S.%f")
        d = d.sort_values("StartTime", kind="stable").reset_index(drop=True)
        d, m = thin(d)
        y = d["Label"].str.contains("From-Botnet").astype(int).to_numpy()
        x = d[["Dur", "TotPkts", "TotBytes", "SrcBytes", "sTos", "dTos", "Proto", "Dir", "State"]].copy()
        x[["sTos", "dTos"]] = x[["sTos", "dTos"]].fillna(-1)
        return cal(x, d["StartTime"]), y, ["Proto", "Dir", "State"], None, 100, {"thin": m}
    return f


def amazon(cat):
    def f():
        rows = []
        with gzip.open(RAW / f"amazon/{cat}.jsonl.gz", "rt") as fh:
            for line in fh:
                r = json.loads(line)
                rows.append((int(r["timestamp"]), float(r["rating"]), f"{r.get('title', '')} {r.get('text', '')}"))
        d = pd.DataFrame(rows, columns=["ts", "rating", "text"]).sort_values("ts", kind="stable").reset_index(drop=True)
        d, m = thin(d)
        return d[["text"]].copy(), (d["rating"] >= 4).astype(int).to_numpy(), [], "text", 100, {"thin": m}
    return f


def tlc(month):
    def f():
        d = pd.read_parquet(RAW / f"nyc_tlc/yellow_tripdata_2024-{month}.parquet")
        d = d[(d["payment_type"] == 1) & (d["fare_amount"] > 0) & (d["trip_distance"] > 0)]
        d = d.sort_values("tpep_pickup_datetime", kind="stable").reset_index(drop=True)
        d, m = thin(d)
        y = (d["tip_amount"] / d["fare_amount"] > 0.2).astype(int).to_numpy()
        x = d[["trip_distance", "passenger_count", "fare_amount", "RatecodeID", "PULocationID", "DOLocationID"]].copy()
        x[["passenger_count", "RatecodeID"]] = x[["passenger_count", "RatecodeID"]].fillna(-1)
        x["PULocationID"], x["DOLocationID"] = x["PULocationID"].astype(str), x["DOLocationID"].astype(str)
        return cal(x, d["tpep_pickup_datetime"]), y, ["PULocationID", "DOLocationID"], None, 100, {"thin": m}
    return f


# ---------------------------------------------------------------- wave 2 (amendment A2, confirmation_wave2_A2.json)
RAW2 = ROOT / "data/raw/confirmation_w2"
NATURAL_DELAY: dict = {}  # stream -> per-row natural delay in rows (natural_delay_ND1.json); filled by the loaders


def _row_delay(event: np.ndarray, release: np.ndarray, side: str) -> np.ndarray:
    """First row whose event time is at/after (side='left') or after (side='right') the release, minus own row; >= 1;
    a release after the last event gives n + 1 (never arrives)."""
    n = len(event)
    idx = np.searchsorted(event, release, side=side)
    d = np.maximum(idx - np.arange(n), 1)
    return np.where(idx >= n, n + 1, d).astype(np.int64)


def hotels():
    d = pd.read_csv(RAW2 / "hotel_bookings/hotels.csv")
    arr = pd.to_datetime(d["arrival_date_year"].astype(str) + "-" + d["arrival_date_month"] + "-" + d["arrival_date_day_of_month"].astype(str), format="%Y-%B-%d")
    booked = arr - pd.to_timedelta(d["lead_time"], unit="D")
    o = np.argsort(booked.to_numpy(), kind="stable")
    d, booked = d.iloc[o].reset_index(drop=True), booked.iloc[o].reset_index(drop=True)
    y = (d["is_canceled"] == 1).astype(int).to_numpy()
    rel = pd.to_datetime(d["reservation_status_date"])  # cancellation, check-out or no-show date (source data dictionary)
    rel = rel.where(rel >= booked, booked)  # data errors: release before booking -> booking date
    NATURAL_DELAY["hotel_bookings"] = _row_delay(booked.to_numpy(), rel.to_numpy(), "right")  # day resolution: from the next day
    cat = ["hotel", "arrival_date_month", "meal", "country", "market_segment", "distribution_channel", "reserved_room_type", "deposit_type", "agent", "company", "customer_type"]
    num = ["lead_time", "arrival_date_week_number", "arrival_date_day_of_month", "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children", "babies",
           "is_repeated_guest", "previous_cancellations", "previous_bookings_not_canceled", "adr"]  # fmt: skip
    x = d[num + cat].copy()
    x["children"] = x["children"].fillna(0)
    return x, y, cat, None, 100, {}


def chicago():
    d = pd.read_csv(RAW2 / "chicago_crimes/crimes_2023.csv")
    d["date"] = pd.to_datetime(d["date"])
    d = d.sort_values("date", kind="stable").reset_index(drop=True)
    d, m = thin(d)
    y = d["arrest"].astype(str).str.lower().eq("true").astype(int).to_numpy()
    cat = ["primary_type", "description", "location_description", "beat", "district", "ward", "community_area", "fbi_code"]
    x = d[cat].astype(str).copy()
    x["domestic"] = d["domestic"].astype(str).str.lower().eq("true").astype(int)
    return cal(x, d["date"]), y, cat, None, 100, {"thin": m}


def nyc311():
    d = pd.read_csv(RAW2 / "nyc_311/sr_2024_03.csv", dtype=str)
    c0, c1 = pd.to_datetime(d["created_date"]), pd.to_datetime(d["closed_date"])
    o = np.argsort(c0.to_numpy(), kind="stable")
    d, c0, c1 = d.iloc[o].reset_index(drop=True), c0.iloc[o].reset_index(drop=True), c1.iloc[o].reset_index(drop=True)
    dt = (c1 - c0).dt.total_seconds()
    y = ((dt >= 0) & (dt <= 72 * 3600)).fillna(False).astype(int).to_numpy()
    rel = c0 + pd.to_timedelta(72, unit="h")
    rel = rel.where(~(y.astype(bool)), c1)  # closed within 72 h: known at closing; otherwise known at 72 h
    NATURAL_DELAY["nyc_311_2024_03"] = _row_delay(c0.to_numpy(), rel.to_numpy(), "left")
    cat = ["agency", "complaint_type", "descriptor", "location_type", "incident_zip", "borough", "open_data_channel_type"]
    x = d[cat].fillna("NA").copy()
    x, m = thin(cal(x, c0))
    y = y[:: m]
    assert m == 1, "natural delays assume no thinning"
    return x, y, cat, None, 100, {"thin": m}


POOL_W2 = [("hotel_bookings", "hospitality", "hotel_bookings", hotels), ("chicago_crimes_2023", "public safety", "chicago_crimes", chicago),
           ("nyc_311_2024_03", "civic services", "nyc_311", nyc311)]  # fmt: skip


# ---------------------------------------------------------------- wave 3 (amendment A3, confirmation_wave3_A3.json)
RAW3 = ROOT / "data/raw/wave3"


def gas():
    rows, ys = [], []
    for b in range(1, 11):  # batches 1-10 in chronological order, file order within a batch
        for line in (RAW3 / f"gas_sensor_drift/batch{b}.dat").read_text().split("\n"):
            if not line.strip():
                continue
            head, *kv = line.split()
            ys.append(int(head.split(";")[0]))  # class;concentration -> class only (concentration excluded)
            v = np.zeros(128)
            for t in kv:
                i, val = t.split(":")
                v[int(i) - 1] = float(val)
            rows.append(v)
    x = pd.DataFrame(np.array(rows), columns=[f"f{i}" for i in range(1, 129)])
    return x, np.array(ys), [], None, 100, {"n_classes": int(len(set(ys)))}


def unsw(extra_drop=()):
    names = pd.read_csv(RAW3 / "unsw_nb15/NUSW-NB15_features.csv", encoding="latin-1")["Name"].str.strip().tolist()
    d = pd.concat([pd.read_csv(RAW3 / f"unsw_nb15/UNSW-NB15_{i}.csv", header=None, names=names, low_memory=False, encoding="latin-1") for i in range(1, 5)], ignore_index=True)
    d.columns = [c.strip() for c in d.columns]
    lab = next(c for c in d.columns if c.lower() == "label")
    st = next(c for c in d.columns if c.lower() == "stime")
    d = d.iloc[np.argsort(pd.to_numeric(d[st], errors="coerce").to_numpy(), kind="stable")].reset_index(drop=True)
    d, m = thin(d)
    y = pd.to_numeric(d[lab], errors="coerce").fillna(0).astype(int).to_numpy()
    drop = {"srcip", "sport", "dstip", "dsport", "stime", "ltime", "attack_cat", "label"} | set(extra_drop)
    cat = [c for c in d.columns if c.lower() in ("proto", "state", "service")]
    num = [c for c in d.columns if c.lower() not in drop and c not in cat]
    x = d[num].apply(pd.to_numeric, errors="coerce").fillna(0)
    x[cat] = d[cat].astype(str)
    return x, y, cat, None, 100, {"thin": m}


def cic(raw=None, skip=()):
    fs = sorted(f for f in (raw or RAW3 / "cic_ids2017").rglob("*.csv") if not any(f.name.startswith(k) for k in skip))
    if not fs:
        raise RuntimeError("not obtained: the official download requires a registration form with personal details; left for the user")
    d = pd.concat([pd.read_csv(f, encoding="latin-1", low_memory=False) for f in fs], ignore_index=True)
    d.columns = [c.strip() for c in d.columns]
    d = d[d["Label"].astype(str) != "Label"]
    ts = pd.to_datetime(d["Timestamp"], dayfirst=True, errors="coerce", format="mixed")
    d = d.iloc[np.argsort(ts.to_numpy(), kind="stable")].reset_index(drop=True)
    d, m = thin(d)
    y = (d["Label"].astype(str).str.strip().str.upper() != "BENIGN").astype(int).to_numpy()
    drop = {"Flow ID", "Source IP", "Destination IP", "Source Port", "Destination Port", "Timestamp", "Label"}
    x = d[[c for c in d.columns if c not in drop]].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).fillna(0)
    return x, y, [], None, 100, {"thin": m}


POOL_W3 = [("gas_sensor_drift", "chemical sensing", "uci_gas_drift", gas), ("cic_ids2017", "network intrusion", "cic_ids2017", cic),
           ("unsw_nb15", "network intrusion", "unsw_nb15", unsw)]  # fmt: skip


# wave 5 (amendment A5): UNSW-NB15 without the time-to-live fields
POOL_W5 = [("unsw_nb15_nottl", "network intrusion", "unsw_nb15", lambda: unsw(("sttl", "dttl", "ct_state_ttl")))]


# ---------------------------------------------------------------- wave 4 (amendment A4, confirmation_wave4_A4.json)
RAW4 = ROOT / "data/raw/wave4/cic_ids2017/extracted"
POOL_W4 = [("cic_ids2017", "network intrusion", "cic_ids2017", lambda: cic(RAW4, skip=("Monday",)))]  # amendment A4b: Monday is the benign-only baseline day


def unavailable(reason):
    def f():
        raise RuntimeError(reason)
    return f


POOL = [  # (stream, family, group, loader)
    ("steel", "industrial", "steel", steel),
    ("metropt3", "industrial", "metropt3", metropt3),
    ("unsw_nb15", "security", "unsw_nb15", unavailable("not downloaded: the source is a SharePoint folder share that serves no direct file download")),
    ("cic_ids2017", "security", "cic_ids2017", unavailable("not downloaded: the source requires a registration form with personal details (name, email, institution); left for the user")),
    ("ctu13_s1", "security", "ctu13", ctu(42)), ("ctu13_s9", "security", "ctu13", ctu(50)), ("ctu13_s10", "security", "ctu13", ctu(51)),
    ("amazon_all_beauty", "text", "amazon_reviews", amazon("All_Beauty")), ("amazon_gift_cards", "text", "amazon_reviews", amazon("Gift_Cards")),
    ("amazon_magazines", "text", "amazon_reviews", amazon("Magazine_Subscriptions")),
    ("tlc_2024_01", "transport", "nyc_tlc", tlc("01")), ("tlc_2024_02", "transport", "nyc_tlc", tlc("02")), ("tlc_2024_03", "transport", "nyc_tlc", tlc("03")),
]  # fmt: skip


def featuriser(x_fit: pd.DataFrame, cat: list[str], text: str | None):
    if text is not None:
        tf = TfidfVectorizer(max_features=20000, sublinear_tf=True).fit(x_fit[text])
        svd = TruncatedSVD(64, random_state=0).fit(tf.transform(x_fit[text]))
        return lambda a: svd.transform(tf.transform(a[text]))
    num = [c for c in x_fit.columns if c not in cat]
    med = x_fit[num].replace([np.inf, -np.inf], np.nan).median()
    sc = StandardScaler().fit(x_fit[num].replace([np.inf, -np.inf], np.nan).fillna(med))
    oh = OneHotEncoder(handle_unknown="ignore", min_frequency=20, sparse_output=False).fit(x_fit[cat].astype(str)) if cat else None

    def f(a):
        parts = [sc.transform(a[num].replace([np.inf, -np.inf], np.nan).fillna(med))]
        if oh is not None:
            parts.append(oh.transform(a[cat].astype(str)))
        return np.hstack(parts)

    return f


def hgb():
    return HistGradientBoostingClassifier(max_iter=100, max_depth=4, learning_rate=0.1, random_state=0)


def build(stream, family, group, loader) -> list[dict]:
    x, y, cat, text, delay, meta = loader()
    n = len(x)
    n15, n30, n50 = int(0.15 * n), int(0.30 * n), int(0.50 * n)
    k = min(MAX_EPS, (n - n50) // T_EP)
    if k < 1:
        raise ValueError(f"fewer than one replay episode (n={n})")
    for lo, hi, what in ((0, n15, "first 15%"), (0, n30, "first 30%")):
        if len(np.unique(y[lo:hi])) < 2:
            raise ValueError(f"one class in the {what}")
    f = featuriser(x.iloc[:n30], cat, text)
    x30 = f(x.iloc[:n30])
    end = n50 + k * T_EP
    xe, ye = f(x.iloc[n50:end]), y[n50:end]
    if SEPARATE_PREP_B:  # sensitivity (review 2026-12-13): pair B's incumbent gets preprocessing fitted on its own 15%
        f15 = featuriser(x.iloc[:n15], cat, text)
        m15, xe15 = hgb().fit(f15(x.iloc[:n15]), y[:n15]), f15(x.iloc[n50:end])
    else:  # registered (amendment A1): one preprocessing fitted on the first 30% (unlabelled covariates) for all models
        m15, xe15 = hgb().fit(x30[:n15], y[:n15]), xe
    m30 = hgb().fit(x30, y[:n30])
    pairs = {"A": (LogisticRegression(max_iter=300).fit(x30, y[:n30]), m30, xe), "B": (m15, m30, xe15)}  # fmt: skip
    starts = np.array([n50 + i * T_EP for i in range(k)], dtype=np.int64)
    out = []
    for p, (m0, m1, xe0) in pairs.items():
        y0, y1 = m0.predict(xe0), m1.predict(xe)
        l0 = (y0 != ye).astype(np.int8).reshape(k, T_EP)
        l1 = (y1 != ye).astype(np.int8).reshape(k, T_EP)
        disagree = (y0 != y1).astype(np.int8).reshape(k, T_EP)  # label-free: predictions only (selector input)
        name = f"{stream}__{p}"
        np.savez(OUT / f"{name}.npz", l0=l0, l1=l1, starts=starts, disagree=disagree)
        adv = (l0.astype(float) - l1).mean(axis=1)
        out.append({"name": name, "stream": stream, "pair": p, "family": family, "group": group, "status": "built",
                    "delay": delay, "n_rows": n, "K": int(k), "pos_rate": float(y.mean()), **meta,
                    "content_sha256": hashlib.sha256(l0.tobytes() + l1.tobytes() + starts.tobytes()).hexdigest(),
                    "incumbent_err": float(l0.mean()), "challenger_err": float(l1.mean()),
                    "disagreement": float((l0 != l1).mean()), "n_challenger_better": int((adv > 0).sum())})  # fmt: skip
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stats = []
    for stream, family, group, loader in {"2": POOL_W2, "3": POOL_W3, "4": POOL_W4, "5": POOL_W5}.get(os.environ.get("CONF_WAVE", ""), POOL):
        try:
            ss = build(stream, family, group, loader)
        except Exception as e:  # recorded, never silently dropped
            ss = [{"name": stream, "stream": stream, "family": family, "group": group, "status": "unbuildable",
                   "reason": repr(e)[:300], "trace": traceback.format_exc()[-600:]}]  # fmt: skip
        stats += ss
        for s in ss:
            print(f"{s['name']:26s} {s['status']:11s} " + (f"K={s['K']:2d} d={s['delay']} e0={s['incumbent_err']:.3f} e1={s['challenger_err']:.3f} dis={s['disagreement']:.3f}"
                  if s["status"] == "built" else s["reason"][:110]), flush=True)  # fmt: skip
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1) + "\n")
    print("stream-pairs built", sum(s["status"] == "built" for s in stats), "of entries", len(stats))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
