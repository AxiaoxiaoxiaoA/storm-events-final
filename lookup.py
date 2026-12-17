import sqlite3

import pandas as pd


def find_events(state):
    con = sqlite3.connect("storm.db")
    q = """
    SELECT e.event_id, e.state, t.event_type_name, e.begin_date_time,
           e.event_narrative
    FROM events e
    JOIN event_types t ON t.event_type_id = e.event_type_id
    WHERE e.state = ?
    ORDER BY e.begin_date_time DESC
    LIMIT 20
    """
    out = pd.read_sql_query(q, con, params=(state,))
    con.close()
    return out


print(find_events("TEXAS").head())
