import re
import sqlite3

import pandas as pd


def money(x):
    if pd.isna(x):
        return None
    x = str(x).strip()
    if x in ("K", "M", "B"):
        return None
    if x.endswith("K"):
        return float(x[:-1]) * 1000
    if x.endswith("M"):
        return float(x[:-1]) * 1000000
    if x.endswith("B"):
        return float(x[:-1]) * 1000000000
    return float(x)


def tz_offset(s):
    m = re.search(r"([+-]?\d+)$", s)
    if m:
        return int(m.group(1))
    return {
        "EST": -5, "CST": -6, "MST": -7, "PST": -8,
        "HST": -10, "AKST": -9, "AST": -4, "SST": -11, "GST": 10,
    }[s]


record = pd.read_csv("data/record.csv")
detail_files = record.loc[record["kind"] == "details", "filename"].tolist()
fat_files = record.loc[record["kind"] == "fatalities", "filename"].tolist()
print(len(detail_files), "detail files,", len(fat_files), "fatality files")

parts = []
for f in detail_files:
    print("read", f)
    parts.append(pd.read_csv(
        "data/raw/" + f,
        low_memory=False,
        dtype={"STATE_FIPS": str, "CZ_FIPS": str, "TOR_OTHER_CZ_FIPS": str},
    ))
d = pd.concat(parts, ignore_index=True)
del parts
d.columns = d.columns.str.lower()
print("details", d.shape)

d.loc[d["state"] == "IL", "state"] = "ILLINOIS"

ep = d[["episode_id", "episode_narrative"]].drop_duplicates("episode_id").copy()
ep = ep.sort_values("episode_id").reset_index(drop=True)

names = sorted(d["event_type"].unique())
et = pd.DataFrame({
    "event_type_id": list(range(1, len(names) + 1)),
    "event_type_name": names,
})
d["event_type_id"] = d["event_type"].map(dict(zip(names, et["event_type_id"])))
d = d.drop(columns=["event_type", "episode_narrative"])

d["damage_property_raw"] = d["damage_property"]
d["damage_crops_raw"] = d["damage_crops"]
d["damage_property"] = d["damage_property_raw"].apply(money)
d["damage_crops"] = d["damage_crops_raw"].apply(money)

d["begin_date_time"] = pd.to_datetime(
    d["begin_date_time"], format="%d-%b-%y %H:%M:%S"
).dt.strftime("%Y-%m-%d %H:%M:%S")
d["end_date_time"] = pd.to_datetime(
    d["end_date_time"], format="%d-%b-%y %H:%M:%S"
).dt.strftime("%Y-%m-%d %H:%M:%S")
d["utc_offset_hours"] = d["cz_timezone"].apply(tz_offset)

event_cols = [
    "event_id", "episode_id", "event_type_id", "state", "state_fips", "year",
    "month_name", "cz_type", "cz_fips", "cz_name", "wfo", "begin_yearmonth",
    "begin_day", "begin_time", "end_yearmonth", "end_day", "end_time",
    "begin_date_time", "cz_timezone", "utc_offset_hours", "end_date_time",
    "injuries_direct", "injuries_indirect", "deaths_direct", "deaths_indirect",
    "damage_property", "damage_crops", "damage_property_raw", "damage_crops_raw",
    "source", "magnitude", "magnitude_type", "flood_cause", "category",
    "tor_f_scale", "tor_length", "tor_width", "tor_other_wfo",
    "tor_other_cz_state", "tor_other_cz_fips", "tor_other_cz_name",
    "begin_range", "begin_azimuth", "begin_location", "end_range",
    "end_azimuth", "end_location", "begin_lat", "begin_lon", "end_lat",
    "end_lon", "event_narrative", "data_source",
]
d = d[event_cols]

parts = []
for f in fat_files:
    print("read", f)
    parts.append(pd.read_csv("data/raw/" + f, low_memory=False))
f = pd.concat(parts, ignore_index=True)
del parts
f.columns = f.columns.str.lower()
f = f.drop(columns=["event_yearmonth"])
f["fatality_date"] = pd.to_datetime(
    f["fatality_date"], format="%m/%d/%Y %H:%M:%S"
).dt.strftime("%Y-%m-%d %H:%M:%S")
f["fatality_age"] = f["fatality_age"].astype("Int64")
fat_cols = [
    "event_id", "fatality_id", "fat_yearmonth", "fat_day", "fat_time",
    "fatality_type", "fatality_date", "fatality_age", "fatality_sex",
    "fatality_location",
]
f = f[fat_cols]
print("fatalities", f.shape)

con = sqlite3.connect("storm.db")
con.execute("PRAGMA foreign_keys = ON")

et.to_sql("event_types", con, if_exists="append", index=False)
ep.to_sql("episodes", con, if_exists="append", index=False)
print("loading events ...")
d.to_sql("events", con, if_exists="append", index=False, chunksize=50000)
print("loading fatalities ...")
f.to_sql("fatalities", con, if_exists="append", index=False)
con.commit()

cur = con.cursor()

n = cur.execute("SELECT COUNT(*) FROM events").fetchone()[0]
assert n == len(d), f"events: loaded {n}, expected {len(d)}"

n = cur.execute("SELECT COUNT(*) FROM fatalities").fetchone()[0]
assert n == len(f), f"fatalities: loaded {n}, expected {len(f)}"

n = cur.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
assert n == len(ep), f"episodes: loaded {n}, expected {len(ep)}"

n = cur.execute("SELECT COUNT(*) FROM event_types").fetchone()[0]
assert n == len(et), f"event_types: loaded {n}, expected {len(et)}"

n = cur.execute("""
    SELECT COUNT(*) FROM fatalities
    WHERE event_id NOT IN (SELECT event_id FROM events)
""").fetchone()[0]
assert n == 0, f"{n} fatalities have no matching event"

n = cur.execute("""
    SELECT COUNT(*) FROM events
    WHERE end_date_time < begin_date_time
""").fetchone()[0]
assert n == 0, f"{n} events end before they begin"

n = cur.execute("""
    SELECT COUNT(*) FROM events
    WHERE damage_property < 0 OR damage_crops < 0
""").fetchone()[0]
assert n == 0, f"{n} events have negative damage"

n = cur.execute("""
    SELECT COUNT(*) FROM events WHERE utc_offset_hours IS NULL
""").fetchone()[0]
assert n == 0, f"{n} events have no UTC offset"

print("rows:", len(d), len(f), len(ep), len(et))
print("checks passed")
con.close()
