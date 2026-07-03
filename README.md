# San Diego — ATTOM Neighborhoods & Census Tracts (self-contained map)

Interactive map of San Diego geographic units with demographic / real-estate context attributes as
choropleth colors and range filters. **Everything is in this folder** — all boundaries, the full ATTOM
dataset, the listing→tract crosswalk, and the scripts that built them. Nothing else is required to view it.

---

## 1. Bring it up (view the map)

**Easiest:** double-click **`serve.command`** — it starts a local web server and opens the map in your browser.

**Or from a terminal:**
```bash
cd sd_neighborhood_census_map
python3 -m http.server 8777 --bind 127.0.0.1
# then open:  http://127.0.0.1:8777/sd_census_neighborhoods_map.html
```
Press `Ctrl+C` to stop the server.

Only the Python **standard library** and a browser are needed to view — no `pip install`.
An internet connection is required for the basemap tiles + Leaflet (loaded from a CDN).

> **Why a server (not just double-clicking the HTML)?** The three coarse neighborhood levels
> (14 / 189 / 193) and the census tracts are embedded in the HTML, so it *does* open by double-clicking
> `sd_census_neighborhoods_map.html`. But the **Street level (12,925 areas)** is 14.6 MB and lazy-loads
> `gis/sd_attom_nbhd_s.geojson` at runtime — browsers block that read from a `file://` page, so street
> level only appears when the map is **served** (via `serve.command` or `http.server`). Serving is the
> way to get the *whole* thing.

### What you can do on the map
- **Neighborhood level** — switch ATTOM granularity: Macro districts (14) · Neighborhoods (189) ·
  Sub-neighborhoods (193) · Street level (12,925).
- **Color neighborhoods by** — 25 attributes → viridis choropleth + legend (5th–95th pct scale).
- **Filter range** — min/max hides areas outside the band; live count of what's shown.
- **Find neighborhood** (by name) / **Find census tract** (by number or GEOID); **Census tracts** toggle.
- Click any shape → full ATTOM profile popup.

---

## 2. What's in the folder

```
sd_neighborhood_census_map/
├── serve.command                       ← double-click to run + open the map
├── sd_census_neighborhoods_map.html    ← the map (tracts + m/n/b embedded; s lazy-loaded)
├── build_map.py                        ← rebuilds the HTML from gis/*.geojson
├── requirements.txt                    ← deps for the scripts (not needed to view)
├── .env.example                        ← DB creds template (only to regenerate ATTOM data)
├── gis/
│   ├── sd_census_tracts.geojson        ← 736 tracts, San Diego County (Census TIGER 2023)
│   ├── sd_attom_nbhd_m.geojson         ← ATTOM macro districts (14)   + 25 curated stats
│   ├── sd_attom_nbhd_n.geojson         ← ATTOM neighborhoods (189)    + 25 curated stats
│   ├── sd_attom_nbhd_b.geojson         ← ATTOM sub-neighborhoods (193)+ 25 curated stats
│   ├── sd_attom_nbhd_s.geojson         ← ATTOM street level (12,925)  + 25 curated stats  (14.6 MB)
│   └── sd_neighborhoods.geojson        ← 124 Zillow city neighborhoods (legacy, unused by the map)
├── data/
│   ├── attom_neighborhood_full.parquet ← FULL ATTOM data: 13,321 rows × 625 cols, all 4 levels,
│   │                                      ALL 620 stat columns (join to gis on `id`)
│   └── listing_census_tract.parquet    ← every listing → its census tract (265,370 rows, 99.85% matched)
└── scripts/
    ├── extract_census_tracts.py        ← download TIGER → gis/sd_census_tracts.geojson (no DB)
    ├── extract_attom_neighborhoods.py  ← DB → gis/sd_attom_nbhd_{m,n,b,s}.geojson (25 curated attrs)
    ├── extract_attom_full.py           ← DB → data/attom_neighborhood_full.parquet (all 620 cols)
    └── build_listing_tract_crosswalk.py← listings parquet → data/listing_census_tract.parquet
```
Total ≈ 36 MB.

---

## 3. Data sources
- **Census tracts** — US Census cartographic boundary file `cb_2023_06_tract_500k`, county `073`,
  EPSG:4326, simplified.
- **ATTOM neighborhoods + stats** — backend Postgres tables `attom.neighborhood` (MultiPolygon geometry,
  jsonb) joined to `attom.neighborhood_stats` (620 columns) on `id = geo_id`; level = `geo_type`
  (`neighborhood_lev_m/n/b/s`). The whole table is the San Diego–Chula Vista–Carlsbad metro (13,321 rows).
- **Listing→tract** — point-in-polygon of `sd_2020_v4` listing lat/lon against the tract polygons
  (EPSG:3310, `within` + a 150 m nearest fallback).

The map shows **25 curated** pricing-relevant attributes; the **full 620** are in
`data/attom_neighborhood_full.parquet` (join to the geojsons on `id` for geometry).

---

## 4. Regenerate the data (optional)

Only needed if you want to rebuild from source; the outputs above are already included.

```bash
python3 -m pip install -r requirements.txt

# a) census tracts — no credentials needed
python3 scripts/extract_census_tracts.py

# b) ATTOM neighborhoods (needs DB creds)
cp .env.example .env        # then fill in POSTGRES_* values
python3 scripts/extract_attom_neighborhoods.py   # → gis/sd_attom_nbhd_{m,n,b,s}.geojson
python3 scripts/extract_attom_full.py            # → data/attom_neighborhood_full.parquet

# c) listing → tract crosswalk (needs the listings parquet, not shipped here)
LISTINGS_PARQUET=/path/to/sd_2020_v4.parquet python3 scripts/build_listing_tract_crosswalk.py

# d) rebuild the map HTML from the gis/ geojsons
python3 build_map.py
```
