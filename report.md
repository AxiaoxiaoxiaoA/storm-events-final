---
title: "NOAA Storm Events, 2004–2023: Injuries, Reported Property Damage, and Where Fatalities Occur"
author: "Xiaochu Zhang (gha26001) · STAT/BIST 5225 Final Project"
date: "December 17, 2026"
---
# AI Disclaimer

I declare that no generative AI tools were used in any part of this project, including the code, the analysis, and the report.

# Executive Summary

I used NOAA's Storm Events Database to look at weather injuries, reported property damage, and deaths. I downloaded the bulk files for 2004 through 2023 and loaded the details and fatalities records into a SQLite database with four tables. NOAA's event type list is not consistent across the whole period, so I restrict the study to 2006–2023. That part has 1,139,551 events and 15,433 fatality records. I ask two questions: which event types have the most injuries and reported property damage, and where people were when they died. For the second question I also check whether the answer changes by event type.

Tornadoes have the most injuries: 17,739, which is about 29 percent of the 60,808 total. Excessive heat (7,691) and heat (6,266) come next. Reported property damage follows a different pattern. Flash floods top the list at USD 87.5 billion, with hurricanes at USD 71.1 billion and wildfires at USD 33.3 billion. Heat events produce many injuries but report very little damage, while floods and hurricanes do the opposite.

Deaths are more concentrated. Excessive heat and heat account for 2,357 and 2,129 deaths. Next are tornadoes (1,544), flash floods (1,259), rip currents (989), and winter weather (953). Where those people died also varies by type. Tornado deaths are common in mobile/trailer homes (547) and permanent homes (536). Flash flood deaths are often in vehicles (574) or water (284). Almost all rip current deaths are in water (970 out of 989), while 814 of the 953 winter weather deaths are in vehicles. Excessive heat is less clear because 1,417 of 2,357 deaths have an unknown location.

These are reported events and not a full account of risk. About 20 percent of events in this period have no property damage value, and the damage numbers are not inflation adjusted. Reporting also depends on population, wealth, and local practices. I treat the results as a description of the NOAA records, not as estimates of cause and effect.

\newpage

# Detailed Report

## 1. Data and study period

The Storm Events Database is NOAA's record of severe weather that caused injuries, deaths, or notable damage. For each year, the bulk download has three gzipped CSV files. Details holds one row per event, fatalities holds one row per person killed, and locations holds points for some events (NOAA NCEI, 2026a). I downloaded 2004–2023 from the NCEI directory. The script reads the directory listing each time, picks the newest revision for each year and file kind, and records the filenames plus creation dates in `data/record.csv`. No full revision filename is hard-coded. The download has 60 files.

After loading, the details files contain 1,245,936 events and the fatalities files contain 17,253 rows. There are also 229,212 episodes and 55 event types. The number of event types changes early in the period: 36 in 2004, 40 in 2005, and 44 in 2006. I use 2006–2023 because I don't want that change to drive the type comparisons. That subset has 1,139,551 events and 15,433 fatality records. I still keep 2004 and 2005 in the database, since the loading checks use all 20 years.

I left the locations files out. They have 1,359,106 rows, and 102,709 of them use an event ID that does not appear in the details files. Most of those are in 2006 and 2022. None of my questions uses coordinates, so a locations table would not add anything here; I report the orphan count instead.

## 2. Database design and normalization

There are four tables. `events` is the main table. It has one row per event, `event_id` as primary key, and foreign keys to `episodes` and `event_types`. Its other columns cover time, location, injuries, deaths, damage, and text. `episodes` holds one narrative per episode. `event_types` is a lookup table with the 55 type names. `fatalities` is a child of `events`, so an event can have zero, one, or many fatalities. The key-column ERD is Figure 4 in the appendix; the full ERD and `schema.sql` are in the repository.

The raw details file repeats `EPISODE_NARRATIVE` for every event in an episode. I moved the narrative into `episodes` so it only has to be edited in one place. The event type name repeats too, so it became the `event_types` lookup. Fatalities are a separate table because one event can have many of them; keeping them in `events` would repeat the event columns. This avoids repeating episode and type details on every row. In normalization terms, the narrative depends on `episode_id` rather than on the event, and the type name depends on `event_type_id`; moving them out addresses the main 2NF/3NF issues.

I kept a few things that are not fully normalized on purpose. The raw damage strings sit next to the numeric damage columns, and the original year/month/day/time columns stay next to the converted datetime. They make the cleaning easy to check but are not used in the results. State names stay in `events`; I don't rank states, so a state lookup would not serve a purpose.

`fatalities` uses `(event_id, fatality_id)` as its primary key. A single `FATALITY_ID` is not unique across the full period: 17,253 rows contain 16,789 distinct IDs, and 464 IDs appear in two different events. The pair is unique, so every row can be kept.

## 3. Cleaning and checks

I built the database directly from the raw CSVs. The cleaning rules are written out in README.md and applied by `build_db.py`. Damage values such as `10K`, `1.5M`, and `2B` are converted to dollars. Nine values that were just `K` or `M` are treated as missing. I keep missing damage as `NULL`, not zero, and keep the original strings as raw columns. Across the 20 years, 304,229 property damage cells (24.4 percent) and 336,901 crop damage cells (27.0 percent) are missing.

Event date strings look like `25-OCT-23 02:30:00`, with a two-digit year. I parse them with pandas and store the result as `YYYY-MM-DD HH:MM:SS` so the text sorts correctly. All event start and end times parsed, and no event ends before it starts. Eleven fatality dates are missing; those stay `NULL`. The timezone column has 19 different forms, including `CST-6`, `CDT-5`, some names without a number, and `GST10`. I store the offset in `utc_offset_hours`, with `GST10` as +10, and leave the original string in place. Times stay in local time; the offset column records the difference from UTC.

The state column isn't just the 50 states and DC. It includes territories and bodies of water such as `GULF OF MEXICO` and `LAKE MICHIGAN`, and one row uses `IL`. I changed that one to `ILLINOIS` and left the water and territory labels alone. There are 47,630 territory or water rows. I don't compare states, so I left out a separate state lookup.

I dropped `EVENT_YEARMONTH` from the fatality files. Six of the 20 files don't have it, the files that do include a 999999 value, and it often disagrees with the event month. The event year is available by joining to `events`. For episodes, 62 have more than one distinct narrative and 37,447 have none. I keep the first narrative when there is one and `NULL` when there is none.

After loading, `build_db.py` runs eight assertions. They check that loaded row counts match the raw rows, that episode and event-type counts match the cleaned data, that each fatality has an event, that no event ends before it starts, that damage is not negative, and that every event has a UTC offset. All pass. The final counts are 1,245,936 events, 17,253 fatalities, 229,212 episodes, and 55 event types.

`queries.sql` has seven questions. They use joins, group-by summaries, and subqueries. One of them finds the event types with the most fatalities. `lookup.py` has a `find_events(state)` function that passes the state through a `?` placeholder instead of building SQL text. I added two indexes, one on `events(state)` and one on `events(event_type_id)`. For the state query, `EXPLAIN QUERY PLAN` changes from `SCAN events` to `SEARCH events USING COVERING INDEX idx_events_state`; the outputs are in `output/` and Appendix A3.

## 4. Research questions and methods

For the first question, **which event types have the most injuries and reported property damage in 2006–2023?**, I use events as the unit of analysis. I count events, sum injuries, and sum reported property damage by event type. The damage sums use only the non-missing values. Events with missing damage still count in the event and injury totals. Missing damage stays missing, and the sums are not adjusted for inflation.

The second question asks **where people were when they were killed, and whether that changes by event type**. I use fatality records and join them to events and event types. `FATALITY_LOCATION` has an `Unknown` category, which I keep. Labels outside the largest groups are grouped as `Other` in the figures; the SQL and full output keep the original labels. Both questions are descriptive; I use no confidence intervals or causal models.

## 5. Results

### 5.1 Injuries and reported property damage

Figure 1 and Table 1 show the leading event types for the two measures. Tornadoes account for 17,739 injuries, about 29 percent of the 60,808 total. Excessive heat (7,691) and heat (6,266) add another 23 percent. Winter weather, thunderstorm wind, and hurricanes come next. Tornadoes stand out when the event count is considered: there were 25,215 tornado events, compared with 292,411 thunderstorm-wind events.

The damage ranking looks different. Flash floods have the highest reported total, USD 87.5 billion, and hurricanes are second at USD 71.1 billion. Together they make up about 45 percent of the USD 355.7 billion reported in this sample. Wildfires, tornadoes, floods, hail, and coastal flooding follow. That is not the same ranking as injuries. Heat events cause many injuries but report little property damage, while flash floods and hurricanes produce the largest damage totals.

![Top 10 event types by injuries (left) and reported property damage (right), 2006–2023.](figures/fig1_injuries_damage.png){width=100%}

| Event type | Injuries | Reported property damage (USD billion) |
|:-----------|---------:|---------------------------------------:|
| Tornado | 17,739 | 30.37 |
| Excessive Heat | 7,691 | 0.02 |
| Heat | 6,266 | 0.01 |
| Winter Weather | 5,784 | 0.10 |
| Thunderstorm Wind | 4,068 | 7.13 |
| Hurricane (Typhoon) | 2,854 | 71.08 |
| Lightning | 2,697 | 0.65 |
| Winter Storm | 2,107 | 2.62 |
| Wildfire | 1,831 | 33.29 |
| Ice Storm | 1,514 | 3.17 |

Table 1. Ten event types with the most injuries in 2006–2023. The last column is the sum of non-missing reported property damage. Source: cleaned NOAA Storm Events database.

In the 2006–2023 sample, 227,628 of 1,139,551 events (20.0 percent) have no property damage value. Since the totals add only the reported values, Table 1 and Figure 1 should be read as lower bounds. Types with many missing values are harder to compare, and a few extreme events can move the top of the damage list.

### 5.2 Where fatalities occurred

Table 2 lists the ten event types with the most fatalities. Excessive heat (2,357) and heat (2,129) make up 29.1 percent of the 15,433 fatality records. The six leading types (excessive heat, heat, tornado, flash flood, rip current, and winter weather) account for 9,231 deaths, or 59.8 percent. The top ten in Table 2 account for 73.9 percent. Most of the reported deaths come from a handful of event types.

![Fatality locations, 2006–2023. The nine largest categories are shown separately; the remaining labels are combined into Other.](figures/fig2_fatality_locations.png){width=78%}

| Event type | Fatalities | Share of all fatalities (%) |
|:-----------|-----------:|----------------------------:|
| Excessive Heat | 2,357 | 15.3 |
| Heat | 2,129 | 13.8 |
| Tornado | 1,544 | 10.0 |
| Flash Flood | 1,259 | 8.2 |
| Rip Current | 989 | 6.4 |
| Winter Weather | 953 | 6.2 |
| Thunderstorm Wind | 621 | 4.0 |
| Lightning | 533 | 3.5 |
| Flood | 529 | 3.4 |
| Cold/Wind Chill | 487 | 3.2 |

Table 2. Ten event types with the most fatalities in 2006–2023. Shares use all 15,433 fatality records in the 2006–2023 sample. Source: cleaned NOAA Storm Events database.

Vehicles and towed trailers are the largest overall group (3,315, 21.5 percent), followed by unknown locations (3,213, 20.8 percent) and outside or open areas (2,692, 17.4 percent). Permanent homes account for 2,141 deaths (13.9 percent) and water for 1,889 (12.2 percent). Figure 2 shows the distribution. With so many unknowns, this part of the data has to be read with caution.

Splitting by event type makes the pattern clearer. Figure 3 shows the location shares for the six types with the most deaths. Heat deaths are mostly unknown (60.1 percent for excessive heat), with permanent home and outside/open areas next. Tornado deaths cluster in mobile/trailer homes (35.4 percent) and permanent homes (34.7 percent). Flash flood deaths are often in vehicles or towed trailers (45.6 percent) or in water (22.6 percent). Nearly all rip current deaths are in water (98.1 percent), and most winter weather deaths are in vehicles (85.4 percent). The leading location changes by event type, so the overall ranking hides a lot.

\newpage

![Location shares for the six event types with the most fatalities, 2006–2023. Remaining location labels are grouped into Other.](figures/fig3_location_by_type.png){width=100%}

## 6. Limitations and ethics

The Storm Events data come from reports submitted by weather forecast offices and other sources, so they are not a complete count of all severe weather. Reports are also more likely in places with more people, infrastructure, and local reporting activity. Comparisons across states or event types can therefore reflect reporting habits rather than the frequency of weather. The numbers are not adjusted for population, land area, or exposure. Damage is an estimate too. About one fifth of the 2006–2023 sample has no property damage value, and I leave those cells missing. The sums are not inflation adjusted and a few large events can dominate them. The injury and death fields include both direct and indirect effects, and data entry varies.

The event type list changed around 2006, which is why my sample starts there. Coverage may also change inside 2006–2023, so the type comparisons are descriptive, not estimates of underlying risk. The event death totals and the fatalities file do not quite agree: in this window the events sum to 15,347 deaths, while the fatalities file has 15,433 records. I use the fatality records for the location question and don't use the event death fields in the first question. I report the difference instead of forcing the two counts to match. The fatality file includes age, sex, and location for real people. The results are aggregated, so no individual records appear. About 20.8 percent of locations are `Unknown`; age is missing for 3,874 of 17,253 records (22.5 percent) and sex for 2,900 (16.8 percent). That limits what can be said about who died. Detailed storm tracks would need the separate locations files, which are not in the database. I can't use these results to show that an event type caused a particular death or that a change in reporting explains a change in counts.

\newpage

## References

NOAA National Centers for Environmental Information. (2026a). *Storm Events Database*. https://www.ncei.noaa.gov/access/storm-events-database/ (accessed December 17, 2026).

NOAA National Centers for Environmental Information. (2026b). *Storm Data Bulk CSV Format*. https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/ (accessed December 17, 2026).

\newpage

# Appendix

## A1. Entity-relationship diagram

Figure 4 shows the key columns and relationships. The full attribute diagram and the matching SQL schema are in the repository as `erd/erd_full.png` and `schema.sql`.

![Crow's foot ERD for the four-table database (key columns).](erd/erd_key.png){height=8in}

## A2. Schema

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE episodes (
    episode_id INTEGER PRIMARY KEY,
    episode_narrative TEXT
);

CREATE TABLE event_types (
    event_type_id INTEGER PRIMARY KEY,
    event_type_name TEXT NOT NULL UNIQUE
);

CREATE TABLE events (
    event_id INTEGER PRIMARY KEY,
    episode_id INTEGER NOT NULL,
    event_type_id INTEGER NOT NULL,
    state TEXT NOT NULL,
    state_fips TEXT,
    year INTEGER NOT NULL,
    month_name TEXT,
    cz_type TEXT,
    cz_fips TEXT,
    cz_name TEXT,
    wfo TEXT,
    begin_yearmonth INTEGER,
    begin_day INTEGER,
    begin_time INTEGER,
    end_yearmonth INTEGER,
    end_day INTEGER,
    end_time INTEGER,
    begin_date_time TEXT NOT NULL,
    cz_timezone TEXT,
    utc_offset_hours INTEGER NOT NULL,
    end_date_time TEXT NOT NULL,
    injuries_direct INTEGER,
    injuries_indirect INTEGER,
    deaths_direct INTEGER,
    deaths_indirect INTEGER,
    damage_property REAL,
    damage_crops REAL,
    damage_property_raw TEXT,
    damage_crops_raw TEXT,
    source TEXT,
    magnitude REAL,
    magnitude_type TEXT,
    flood_cause TEXT,
    category TEXT,
    tor_f_scale TEXT,
    tor_length REAL,
    tor_width REAL,
    tor_other_wfo TEXT,
    tor_other_cz_state TEXT,
    tor_other_cz_fips TEXT,
    tor_other_cz_name TEXT,
    begin_range REAL,
    begin_azimuth TEXT,
    begin_location TEXT,
    end_range REAL,
    end_azimuth TEXT,
    end_location TEXT,
    begin_lat REAL,
    begin_lon REAL,
    end_lat REAL,
    end_lon REAL,
    event_narrative TEXT,
    data_source TEXT,
    FOREIGN KEY (episode_id) REFERENCES episodes(episode_id),
    FOREIGN KEY (event_type_id) REFERENCES event_types(event_type_id)
);

CREATE TABLE fatalities (
    event_id INTEGER NOT NULL,
    fatality_id INTEGER NOT NULL,
    fat_yearmonth INTEGER,
    fat_day INTEGER,
    fat_time INTEGER,
    fatality_type TEXT,
    fatality_date TEXT,
    fatality_age INTEGER,
    fatality_sex TEXT,
    fatality_location TEXT,
    PRIMARY KEY (event_id, fatality_id),
    FOREIGN KEY (event_id) REFERENCES events(event_id)
);
```

The build also creates `idx_events_state` on `events(state)` and `idx_events_type` on `events(event_type_id)`.

## A3. Index check

Before the index:

```text
QUERY PLAN
`--SCAN events
```

After `CREATE INDEX idx_events_state ON events(state);`:

```text
QUERY PLAN
`--SEARCH events USING COVERING INDEX idx_events_state (state=?)
```

I ran EXPLAIN on `SELECT event_id FROM events WHERE state = 'TEXAS';`.

## A4. Reproducibility notes

The README rebuilds the project from the raw downloads. `build_db.py` reads the selected files listed in `data/record.csv`, cleans them, loads the four tables, and runs the assertions. `queries.sql` contains the SQL questions; `lookup.py` contains the parameterized lookup function; `analysis.py` produces Figures 1–3 and Tables 1–2. The raw files, the SQLite database, and the virtual environment are excluded from Git. The full-attribute ERD is in the repository.
