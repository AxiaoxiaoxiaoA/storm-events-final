#!/usr/bin/env bash

mkdir -p output
bash download.sh
rm -f storm.db
sqlite3 storm.db < schema.sql
python build_db.py

sqlite3 storm.db "EXPLAIN QUERY PLAN SELECT event_id FROM events WHERE state='TEXAS';" > output/explain_before.txt
sqlite3 storm.db < indexes.sql
sqlite3 storm.db "EXPLAIN QUERY PLAN SELECT event_id FROM events WHERE state='TEXAS';" > output/explain_after.txt
sqlite3 -header -column storm.db < queries.sql > output/query_output.txt

python analysis.py
