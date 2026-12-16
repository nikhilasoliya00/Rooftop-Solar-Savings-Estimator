"""Loads the CSV files in dataset/ into a SQLite database (solar.db) and adds a daily yield view."""
import os
import sqlite3

import pandas as pd

DB = "solar.db"
TABLES = {"cities": "dataset/cities.csv", "daily_weather": "dataset/daily_weather.csv"}


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    for name, path in TABLES.items():
        df = pd.read_csv(path)
        df.to_sql(name, conn, index=False)
        print(f"{name}: {len(df):,} rows")

    conn.executescript(
        """
        create index idx_weather_city_date on daily_weather(city, date);

        -- Energy in kWh produced per kWp of panels on each day. The constants are the same as in
        -- solar_model.py: 1.05 tilt gain, 0.86 system efficiency, -0.4% per degree above 25 C,
        -- cells 20 C hotter than the air, and 3.6 MJ per kWh.
        create view daily_yield as
        select city,
               date,
               substr(date, 1, 4)                       as year,
               substr(date, 6, 2)                       as month,
               radiation_mj_m2 / 3.6                    as sunshine_kwh_m2,
               radiation_mj_m2 / 3.6 * 1.05 * 0.86
                 * min(1.0, 1 - 0.004 * ((temp_max_c + temp_mean_c) / 2 + 20 - 25)) as yield_kwh_kwp
        from daily_weather;
        """
    )
    conn.commit()
    conn.close()
    print(f"created {DB}")


if __name__ == "__main__":
    main()
