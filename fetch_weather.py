"""Downloads daily sunshine and temperature data for the cities in dataset/cities.csv.

Source: Open-Meteo Historical Weather API (https://open-meteo.com), 2015 to 2024.
The GitHub Action in .github/workflows/fetch_weather.yml runs this script and commits the result.
"""
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://archive-api.open-meteo.com/v1/archive"
START, END = "2015-01-01", "2024-12-31"
DAILY = "shortwave_radiation_sum,temperature_2m_max,temperature_2m_mean"


def fetch_city(lat, lon, retries=6):
    params = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "start_date": START, "end_date": END,
        "daily": DAILY, "timezone": "Asia/Kolkata",
    })
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(f"{API_URL}?{params}", timeout=120) as resp:
                return json.load(resp)["daily"]
        except urllib.error.HTTPError as err:
            wait = 30 * (attempt + 1)
            print(f"  HTTP {err.code}, waiting {wait}s before retry {attempt + 1}/{retries}")
            time.sleep(wait)
    raise SystemExit("API did not answer after several retries")


def main():
    with open("dataset/cities.csv", newline="") as f:
        cities = list(csv.DictReader(f))
    rows = []
    for c in cities:
        print(f"fetching {c['city']}")
        d = fetch_city(c["latitude"], c["longitude"])
        for i, day in enumerate(d["time"]):
            rows.append([c["city"], day, d["shortwave_radiation_sum"][i],
                         d["temperature_2m_max"][i], d["temperature_2m_mean"][i]])
        time.sleep(10)
    with open("dataset/daily_weather.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["city", "date", "radiation_mj_m2", "temp_max_c", "temp_mean_c"])
        w.writerows(rows)
    print(f"wrote {len(rows):,} rows for {len(cities)} cities")


if __name__ == "__main__":
    main()
