# Flood exposure in Wallonia: Liège province

Which municipalities in Liège province are most exposed to flood hazard, and how far did the July 2021 flood reach beyond the mapped zones?

An interactive dashboard (Dash, Plotly, GeoPandas) with a map linked to a ranking, an income scatterplot and a district comparison.

## First results (estimates)

| Finding | Value |
|---|---|
| Residents in mapped hazard zones (low or higher), city of Liège | about 12,980 |
| Same measure, Bassenge | about 3,280 (about 36% of residents) |
| Residents in July 2021 flooded areas, Liège / Verviers | about 9,680 / 9,040 |
| Flooded area outside any mapped hazard zone, Verviers | 81% |

## Data (not included in the repository)

| Folder | Content | Source |
|---|---|---|
| `data/flood_liege/` | Flood hazard map, Liège province (Shapefile) | [SPW Géoportail](https://geoportail.wallonie.be/catalogue/14084108-2c7b-4091-b62d-ff0fc235213a.html) |
| `data/sectors/` | Statistical sectors 2026 (Shapefile, EPSG:31370) | [Statbel](https://data.europa.eu/data/datasets/nodeid6965) |
| `data/population/` | Population by statistical sector 2026 (TXT) | [Statbel](https://statbel.fgov.be/en/open-data) |
| `data/income/` | Fiscal statistics on income by municipality (XLSX, 2024 used) | [Statbel](https://statbel.fgov.be/en/open-data/fiscal-statistics-income) |
| `data/floods_2021/` | Flooded areas, July 2021 (created by `download_july2021.py`) | [SPW](https://geoportail.wallonie.be/catalogue/5fa27752-74a6-4cf5-bfb9-d0d5d7e9d35c.html) |

Downloaded in December 2026. Licences: TO CHECK for each dataset.

## Run

Python 3.12, from the project folder:

    python -m venv venv
    venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
    pip install -r requirements.txt

    python exposure_residents.py   # creates exposure_liege.csv
    python download_july2021.py    # fetches the July 2021 areas
    python july2021.py             # creates july2021_liege.csv and .geojson
    python dashboard.py            # then open http://127.0.0.1:8050

The first dashboard start prepares `july2021_light.geojson`. Delete that file if you regenerate the July 2021 data.

Earlier land-only steps, not needed for the dashboard: `flood_share_one_municipality.py` and `flood_share_liege_province.py`.

## Method
- Areas are calculated in Belgian Lambert 72 (EPSG:31370). Overlapping polygons count once.
- Three hazard scenarios: all levels (including very low), low or higher, and high only.
- Residents exposed = sector residents x share of the sector's area in the zone, summed per municipality.
- July 2021 flooded areas combine several SPW layers (digitisation, modelling, surveys, satellite). "Outside mapped hazard" compares them with all hazard levels.
- Map classes are quantiles (up to five). Borders and the flood layer are simplified for display only.
- Income is total net taxable income divided by residents.

## Limitations
- Resident figures assume an even spread within each sector. No buildings, insured values or losses.
- A hazard zone is not a damage forecast, and one flood cannot validate a whole hazard map.
- The two maps were produced differently (for example, river beds may be treated differently).
- Liège province only.
