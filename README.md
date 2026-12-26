Flood Exposure & Historical Flood Analysis — Wallonia (Liège Province)

A 2D geospatial exploratory data analysis (EDA) and interactive dashboard investigating flood hazard exposure, resident vulnerability, and the July 2021 flood event across municipalities and statistical sectors in the Province of Liège, Wallonia.

Project Overview

Wallonia—and the Province of Liège in particular—experienced catastrophic flooding in July 2021 along the Meuse, Vesdre, Ourthe, and Amblève river basins. This project combines official Walloon flood hazard zoning (Aléa d'inondation), Belgian statistical sector boundaries, demographic data, and July 2021 flood extent records to quantify spatial exposure and visualize high-risk areas.

Core Objectives

• Municipal & Provincial Flood Share: Quantify the proportion of land area exposed to low, medium, and high flood hazard zones across Liège municipalities (flood_share_one_municipality.py, flood_share_liege_province.py).
• Resident Exposure Analysis: Cross-reference spatial flood hazard polygons with population/resident statistics at the statistical sector level to estimate human exposure (exposure_residents.py).
• July 2021 Flood Event Comparison: Fetch and analyze empirical spatial data from the July 2021 floods (download_july2021.py, july2021.py) against official regulatory flood hazard maps.
• Interactive Visualization: Explore spatial distributions, municipal rankings, and exposure metrics through an interactive dashboard (dashboard.py).

Repository Structure

Show Code
Download diagram SVG

Data Setup

Raw shapefiles exceed GitHub's 100 MB file size limit and are excluded from version control via .gitignore. However, pre-computed summary outputs (exposure_liege.csv and flood_share_liege.csv) are included in the repository.
To reproduce the full geospatial pipeline from scratch, download the official datasets below and extract them into the data/ directory:
1. Wallonia Flood Hazard Zoning (Aléa d'inondation)
	• Source: Géoportail de la Wallonie (WalOnMap)
	• Files: ALEA_INOND__ALEA.shp (along with .dbf, .shx, .prj, .cpg)
	• Target Directory: data/flood_liege/
2. Belgian Statistical Sectors (2026 — EPSG:31370 / Belgian Lambert 72)
	• Source: Statbel Open Data — Statistical Sectors
	• Files: sh_statbel_statistical_sectors_31370_20260101.shp (and associated sidecar files)
	• Target Directory: data/sectors/
3. July 2021 Flood Event Data
	• Run python download_july2021.py to retrieve the July 2021 flood event datasets locally.

Installation & Usage


1. Clone the Repository

bash
git clone https://github.com/trivierearthur/flood_exposure_wallonia.git
cd flood_exposure_wallonia
Use code with caution.

2. Set Up the Environment

Create a virtual environment and install the required packages from requirements.txt:
bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
Use code with caution.

3. Run the Analysis Pipeline

After placing the shapefiles in data/, execute the scripts in sequence or individually:
bash
# 1. Download July 2021 flood event data
python download_july2021.py

# 2. Compute flood shares for a single municipality or across Liège Province
python flood_share_one_municipality.py
python flood_share_liege_province.py

# 3. Calculate resident exposure metrics
python exposure_residents.py

# 4. Analyze the July 2021 flood footprint
python july2021.py
Use code with caution.

4. Launch the Dashboard

Run the interactive dashboard to explore the spatial layers and municipal metrics:
bash
streamlit run dashboard.py
# (Or `python dashboard.py` if built with Dash/Panel/Plotly)
Use code with caution.

Methodology & Technical Notes

• Coordinate Reference System (CRS): All spatial operations, polygon intersections, and area calculations are standardized in EPSG:31370 (Belge 1972 / Belgian Lambert 72) to ensure metric accuracy across Wallonia.
• Spatial Overlay: Municipal and statistical sector polygons are intersected with ALEA_INOND hazard classes (Aléa faible, moyen, élevé) to compute both absolute flooded area (km²) and relative exposure percentages.
• Pre-computed Outputs: flood_share_liege.csv and exposure_liege.csv store the aggregated tabular results so the dashboard and downstream charts can be inspected without re-running heavy geometric intersections.