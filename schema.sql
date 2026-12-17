PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fatalities;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS event_types;
DROP TABLE IF EXISTS episodes;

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
