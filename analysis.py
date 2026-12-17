import os
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd

os.makedirs("figures", exist_ok=True)
os.makedirs("tables", exist_ok=True)
plt.style.use("seaborn-v0_8-whitegrid")

con = sqlite3.connect("storm.db")

q1 = """
SELECT t.event_type_name,
       COUNT(*) AS events,
       SUM(e.injuries_direct + e.injuries_indirect) AS injuries,
       SUM(e.damage_property) AS property_damage,
       COUNT(e.damage_property) AS damage_reported
FROM events e
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name
ORDER BY injuries DESC
LIMIT 15
"""
d1 = pd.read_sql(q1, con)

q2 = """
SELECT t.event_type_name,
       COUNT(*) AS events,
       SUM(e.damage_property) AS property_damage
FROM events e
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name
ORDER BY property_damage DESC
LIMIT 15
"""
d2 = pd.read_sql(q2, con)

q3 = """
SELECT f.fatality_location,
       COUNT(*) AS fatalities
FROM fatalities f
JOIN events e ON e.event_id = f.event_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY f.fatality_location
ORDER BY fatalities DESC
"""
d3 = pd.read_sql(q3, con)

q4 = """
SELECT t.event_type_name,
       f.fatality_location,
       COUNT(*) AS fatalities
FROM fatalities f
JOIN events e ON e.event_id = f.event_id
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name, f.fatality_location
ORDER BY t.event_type_name, fatalities DESC
"""
d4 = pd.read_sql(q4, con)

q7 = """
SELECT t.event_type_name,
       COUNT(*) AS fatalities
FROM fatalities f
JOIN events e ON e.event_id = f.event_id
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name
ORDER BY fatalities DESC
LIMIT 15
"""
d7 = pd.read_sql(q7, con)

# RQ1
fig, ax = plt.subplots(1, 2, figsize=(15, 6))

t = d1.head(10).sort_values("injuries")
ax[0].barh(t["event_type_name"], t["injuries"], color="steelblue")
ax[0].set_title("Most injuries")
ax[0].set_xlabel("Injuries")
ax[0].set_ylabel("Event type")

t = d2.head(10).sort_values("property_damage")
ax[1].barh(t["event_type_name"], t["property_damage"] / 1e9, color="tomato")
ax[1].set_title("Most reported property damage")
ax[1].set_xlabel("Reported property damage ($ billion)")
ax[1].set_ylabel("Event type")

fig.suptitle("Top event types, 2006-2023", fontsize=15)
fig.tight_layout()
fig.savefig("figures/fig1_injuries_damage.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# RQ2, location total
toploc = d3["fatality_location"].head(9).tolist()
loc = d3.copy()
loc["loc"] = loc["fatality_location"].where(loc["fatality_location"].isin(toploc), "Other")
loc = loc.groupby("loc", as_index=False)["fatalities"].sum().sort_values("fatalities")

fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(loc["loc"], loc["fatalities"], color="seagreen")
ax.set_title("Where people were killed, 2006-2023")
ax.set_xlabel("Fatalities")
ax.set_ylabel("Location")
fig.tight_layout()
fig.savefig("figures/fig2_fatality_locations.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# RQ2, location by event type
top6 = d4.groupby("event_type_name")["fatalities"].sum().sort_values(ascending=False).head(6).index.tolist()
top7 = d3["fatality_location"].head(7).tolist()

d4["loc"] = d4["fatality_location"].where(d4["fatality_location"].isin(top7), "Other")
p = d4[d4["event_type_name"].isin(top6)].pivot_table(
    index="event_type_name", columns="loc", values="fatalities", aggfunc="sum", fill_value=0
)
p = p.reindex(index=top6, columns=top7 + ["Other"], fill_value=0).fillna(0).astype(int)

share = p.div(p.sum(axis=1), axis=0) * 100
share = share.loc[top6[::-1]]

fig, ax = plt.subplots(figsize=(11, 5.5))
share.plot(kind="barh", stacked=True, ax=ax)
ax.set_title("Location of fatalities by event type, 2006-2023")
ax.set_xlabel("Share of fatalities (%)")
ax.set_ylabel("Event type")
ax.legend(title="Location", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
fig.tight_layout()
fig.savefig("figures/fig3_location_by_type.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# Table 1
t1 = d1.head(10).copy()
t1["property_damage"] = (t1["property_damage"] / 1e9).round(2)
t1 = t1.rename(columns={
    "event_type_name": "event_type",
    "property_damage": "property_damage_billion_usd",
    "damage_reported": "damage_reported",
})
t1.to_csv("tables/table1_event_types.csv", index=False)
t1.to_markdown("tables/table1_event_types.md", index=False)

# Table 2
t2 = d7.head(10).copy()
t2["share_pct"] = (t2["fatalities"] / d4["fatalities"].sum() * 100).round(1)
t2 = t2.rename(columns={
    "event_type_name": "event_type",
    "fatalities": "fatalities",
    "share_pct": "share_of_fatalities_pct",
})
t2.to_csv("tables/table2_fatalities_by_type.csv", index=False)
t2.to_markdown("tables/table2_fatalities_by_type.md", index=False)

# appendix table: location by event type
t3 = p.copy()
t3["Total"] = t3.sum(axis=1)
t3.loc["Total"] = t3.sum(axis=0)
t3.to_csv("tables/tableA1_locations_by_type.csv")
t3.to_markdown("tables/tableA1_locations_by_type.md")

print(t1.to_string(index=False))
print()
print(t2.to_string())

con.close()
