"""Load weekly series, and download the public one.

    uv run data.py            # get real railroad data from the Surface Transportation Board (8 MB)
"""

import re
import sys
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SHOPS = HERE.parent / "data" / "repair-records" / "out" / "weekly_volume.csv"
RAIL = OUT / "rail_weekly.csv"
PAGE = "https://www.stb.gov/reports-data/rail-service-data/"
RAILROADS = ("BNSF", "CN", "CSX", "NS", "UP")  # CP and KCS merged in 2023, so their series change meaning

# name -> (category number, variables, sub-variable) in the STB workbook. CN words one of them differently.
MEASURES = {"cars": (3, ("Total",), None), "dwell": (2, ("System", "System (U.S.)"), None), "chemicals": (11, ("Chemicals",), "Originated")}
DATASETS = {"shops": "work orders per week, synthetic", "cars": "cars on line, real",
            "dwell": "hours a car waits in a terminal, real", "chemicals": "carloads of chemicals per week, real"}


def load(name: str) -> dict[str, pd.Series]:
    """Return one weekly series per shop or railroad."""
    if name == "shops":
        if not SHOPS.exists():
            sys.exit("No repair records yet. Run: python3 ../data/repair-records/generate.py")
        table = pd.read_csv(SHOPS, parse_dates=["week_start"])
        return {k: g.set_index("week_start")["work_orders"].astype(float) for k, g in table.groupby("shop_id")}
    if not RAIL.exists():
        sys.exit("No railroad data yet. Run: uv run data.py")
    table = pd.read_csv(RAIL, parse_dates=["week"])
    table = table[table["measure"] == name]
    return {k: g.set_index("week")["value"] for k, g in table.groupby("railroad")}


def has_holiday(week: pd.Timestamp, ends: bool) -> float:
    """1.0 if the week holds a holiday that slows rail work. STB weeks are named by their last day, ours by their first."""
    first = week.date() - timedelta(days=6 if ends else 0)
    for d in (first + timedelta(days=i) for i in range(7)):
        thanksgiving = d.month == 11 and d.weekday() == 3 and 22 <= d.day <= 28
        if thanksgiving or (d.month, d.day) in ((1, 1), (7, 4), (12, 25)):
            return 1.0
    return 0.0


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
        return r.read()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    # The file name holds the latest date, so read the current link from the page.
    links = re.findall(r'href="([^"]*EP724[^"]*Consolidated[^"]*\.xlsx)"', get(PAGE).decode(errors="replace"))
    if not links:
        if not (OUT / "stb.xlsx").exists():
            sys.exit(f"Could not find the workbook. Open {PAGE}, save the consolidated EP 724 file as out/stb.xlsx, "
                     "and run this again.")
        print("Using the saved out/stb.xlsx")
    else:
        url = urllib.parse.urljoin(PAGE, urllib.parse.quote(urllib.parse.unquote(links[0]), safe=":/"))
        print(f"Downloading {urllib.parse.unquote(url.rsplit('/', 1)[1])}...")
        (OUT / "stb.xlsx").write_bytes(get(url))

    print("Reading it (about 20 seconds)...")
    sheet = pd.read_excel(OUT / "stb.xlsx", header=None)
    weeks, body = pd.to_datetime(sheet.iloc[0, 6:]), sheet.iloc[1:]
    rows = []
    for name, (category, variables, sub) in MEASURES.items():
        for railroad in RAILROADS:
            match = body[(body[0] == railroad) & (body[1] == category) & body[4].isin(variables)]
            if sub:
                match = match[match[5] == sub]
            if len(match) != 1:
                print(f"  {name}: no single row for {railroad}, skipped")
                continue
            values = pd.to_numeric(match.iloc[0, 6:], errors="coerce")
            gaps = int(values.isna().sum())
            if gaps:
                print(f"  {name}: {railroad} has {gaps} empty weeks, filled with the week before")
            values = values.ffill().bfill()  # bfill only matters if the very first week is empty
            rows += [{"measure": name, "railroad": railroad, "week": w.date().isoformat(), "value": v}
                     for w, v in zip(weeks, values)]
    table = pd.DataFrame(rows)
    table.to_csv(RAIL, index=False)
    print(f"{table.groupby(['measure', 'railroad']).ngroups} series, {table['week'].min()} to {table['week'].max()}")


if __name__ == "__main__":
    main()
