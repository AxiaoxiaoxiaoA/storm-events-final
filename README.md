# NOAA Storm Events, 2004–2023

STAT/BIST 5225 final project. The database combines NOAA's Storm Events
details and fatalities files for 2004–2023 into one SQLite file and uses it
to answer two descriptive questions about injuries, reported property damage,
and the location of fatalities.

The report is `report.pdf`. The Markdown source is `report.md`.

## Rebuild

Python 3.13 was used; the package versions are in `requirements.txt`.
SQLite's command-line program (`sqlite3`) is also needed.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

bash rebuild.sh
```

`rebuild.sh` runs the whole chain: downloads the NOAA files, creates the
four-table database, loads it, runs the assertions, creates the two indexes,
runs `queries.sql`, and builds the figures and tables. The download step
reuses files already in `data/raw/`, so the first run is the only slow one.

To run the parts separately, from this directory:

```bash
bash download.sh
rm -f storm.db
sqlite3 storm.db < schema.sql
python build_db.py
sqlite3 storm.db < indexes.sql
sqlite3 -header -column storm.db < queries.sql
python analysis.py
```

`python lookup.py` shows a small example of the parameterized state lookup.

The report source can be rebuilt with pandoc and xelatex:

```bash
pandoc report.md -o report.pdf --pdf-engine=xelatex \
  -V geometry:margin=0.85in -V fontsize=11pt -V colorlinks=true
```

## Files

- `download.sh` — finds the latest revision of each year/kind from the NOAA
  directory listing and records the selected filenames in `data/record.csv`.
- `schema.sql` — the four tables: episodes, event_types, events, fatalities.
- `build_db.py` — cleans the raw files, loads the tables, and runs the checks.
- `queries.sql` — the required SQL questions, each with a comment.
- `indexes.sql` — the two indexes; `output/explain_before.txt` and
  `output/explain_after.txt` show the query-plan change.
- `lookup.py` — `find_events(state)`, which uses a `?` placeholder.
- `analysis.py` — makes Figures 1–3 and Tables 1–2.
- `figures/`, `tables/` — the generated results.
- `erd/` — the key-column and full-attribute crow's foot ERDs.
- `output/` — the query output and the two EXPLAIN QUERY PLAN outputs.

## Data notes

The database uses a 2004–2023 snapshot; the analysis is restricted to
2006–2023 because the event-type list is not stable before 2006. The
locations files are downloaded but not loaded: 102,709 of their 1,359,106
rows point to event IDs that are not in the details files.

Cleaning decisions:

- `DAMAGE_PROPERTY` and `DAMAGE_CROPS` become numeric dollar amounts from
  `K`/`M`/`B` strings. Missing values stay `NULL`. Nine bare `K` or `M`
  values were treated as missing. The raw strings are kept.
- `BEGIN_DATE_TIME` and `END_DATE_TIME` are converted from
  `DD-MON-YY HH:MM:SS` to sortable text. `FATALITY_DATE` is converted too.
- `CZ_TIMEZONE` is converted to the integer column `utc_offset_hours`
  (`GST10` -> +10). The original text is kept.
- The state value `IL` is changed to `ILLINOIS`. Territories and bodies of
  water are retained; there are 47,630 such rows.
- `FATALITY_ID` is not unique across events, so `fatalities` has the
  composite primary key `(event_id, fatality_id)`. Duplicate IDs are not
  removed.
- `EVENT_YEARMONTH` from the fatalities files was dropped because it is
  missing in six files and has 999999 sentinel values. The event year comes
  from the join to `events`.
- Episode narratives are repeated within an episode. The 62 episodes with
  more than one narrative use the first one; 37,447 episodes have no
  narrative.

The table counts after loading are 1,245,936 events, 17,253 fatalities,
229,212 episodes, and 55 event types. The checks in `build_db.py` compare
these counts with the raw files and check event-date order, negative damage,
fatality-event links, and timezone offsets.
