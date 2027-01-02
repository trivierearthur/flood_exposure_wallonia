# Beyond the Mapped Zones
### Flood exposure and the July 2021 floods in Liège province, Belgium

*Written assignment, DLBDSEDAV01 Exploratory Data Analysis and Visualization (Task 3), IU International University of Applied Sciences*

## Research questions
1. Which municipalities have the most land and residents in mapped flood hazard zones?
2. How far did the July 2021 floods extend beyond those zones?
3. How does exposure relate to income?

## Dashboard
An interactive map linked to a ranking chart, an income scatterplot and a district comparison. Selecting a municipality in any view highlights it in the others. A menu switches between exposure measures, and the July 2021 flooded areas can be shown on the map.

Built with Python, GeoPandas, Plotly and Dash.

## Selected results (estimates)

| Finding | Value |
|---|---|
| Residents in mapped hazard zones (low or higher), city of Liège | about 12,980 |
| Same measure, Bassenge | about 3,280 (about 36% of residents) |
| Residents in July 2021 flooded areas, Liège / Verviers | about 9,680 / 9,040 |
| Flooded area outside any mapped hazard zone, Verviers | 81% |

## Quick start
The processed files needed by the dashboard are already included in `app_data/`, so no raw data download is required to run the app (requires Python 3.12):

```bash
pip install -r requirements.txt
python dashboard.py            # then open http://127.0.0.1:8050
```

## Rebuild from the raw data
Only needed to reproduce the results from scratch. Because the raw datasets exceed GitHub's file size limits, they are excluded from the repository. 

To rebuild the data:
1. Manually download and extract the first four datasets from the official web portals below into their corresponding `data/` folders.
2. Run `download_july2021.py` (see **How to run**) to automatically fetch the fifth dataset via the SPW API.

| Folder | Content | Source & Direct Page |
|---|---|---|
| `data/flood_liege/` | Flood hazard map, Liège province (Shapefile) | [SPW Géoportail – Aléa d'inondation](https://wallonie.be) |
| `data/sectors/` | Statistical sectors 2026 (Shapefile, EPSG:31370) | [Statbel – Statistical sectors 2026](https://statbel.fgov.be) |
| `data/population/` | Population by statistical sector 2026 (TXT) | [Statbel – Population by statistical sector](https://statbel.fgov.be) |
| `data/income/` | Fiscal statistics on income by municipality (XLSX, 2024 used) | [Statbel – Fiscal statistics on income](https://statbel.fgov.be) |
| `data/floods_2021/` | Flooded areas, July 2021 (fetched via `download_july2021.py`) | [SPW Géoportail – Zones inondées juillet 2021](https://wallonie.be) |

*Data accessed in December 2026. Statbel datasets are licensed under [CC BY 4.0](https://creativecommons.org); SPW datasets are published under the [SPW Open Data Conditions](https://wallonie.be) (free reuse with attribution).*

## How to run

Requires Python 3.12. From the project root folder:

```bash
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

python download_july2021.py    # fetches the July 2021 flooded areas
python exposure_residents.py   # creates exposure_liege.csv
python july2021.py             # creates july2021_liege.csv and .geojson
python make_app_data.py        # refreshes app_data/
```

*Note: Earlier land-only steps (`flood_share_one_municipality.py` and `flood_share_liege_province.py`) are kept in the repository for reference but are not needed for the dashboard.*

## Method
- Areas are calculated in Belgian Lambert 72 (EPSG:31370). Overlapping polygons count once.
- Three hazard scenarios: all levels (including very low), low or higher, and high only.
- Residents exposed = sector residents × share of the sector's area in the zone, summed per municipality.
- July 2021 flooded areas combine several SPW layers (digitisation, modelling, surveys, satellite). "Outside mapped hazard" compares them with all hazard levels.
- Map classes are quantiles (up to five). Borders and the flood layer are simplified for display only.
- Income is total net taxable income divided by residents.

## Limitations
- Resident figures assume an even spread within each sector. No buildings, insured values or losses.
- A hazard zone is not a damage forecast, and one flood cannot validate a whole hazard map.
- The two maps were produced differently (for example, river beds may be treated differently).
- Liège province only.


