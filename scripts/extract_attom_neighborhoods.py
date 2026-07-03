#!/usr/bin/env python3
"""Extract ATTOM neighborhoods per level -> gis/sd_attom_nbhd_{m,n,b,s}.geojson (25 curated attrs).

Reads the backend Postgres DB (attom.neighborhood + attom.neighborhood_stats).
Needs DB creds in ../.env (POSTGRES_SERVER/PORT/USER/PASSWORD/DB). See .env.example.
"""
import os, json, pathlib
import psycopg2, geopandas as gpd
from shapely.geometry import shape, mapping
from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parent.parent
load_dotenv(ROOT / '.env')
GIS = ROOT / 'gis'; GIS.mkdir(exist_ok=True)

# curated pricing-relevant attributes (db_col, label, fmt) — must match build_map.py ATTRS
CUR = [('population','Population','int'),('population_density_sq_mi','Pop density /sq mi','int'),
('median_age','Median age','f1'),('median_household_income','Median HH income','usd'),
('avg_household_income','Avg HH income','usd'),('household_income_per_capita','Income per capita','usd'),
('population_in_poverty_pct','Poverty rate','pct'),('education_bach_degree_pct',"Bachelor's degree",'pct'),
('education_grad_degree_pct','Graduate degree','pct'),('housing_owner_households_median_value','Median home value','usd'),
('housing_median_rent','Median rent','usd'),('housing_units_owner_occupied_pct','Owner-occupied','pct'),
('housing_units_renter_occupied_pct','Renter-occupied','pct'),('housing_units_vacant_pct','Vacant units','pct'),
('housing_median_built_yr','Median year built','int'),('median_length_of_residence_yr','Median tenure yrs','f1'),
('households_family_pct','Family households','pct'),('household_size_avg','Avg HH size','f1'),
('median_travel_time_to_work_mi','Median commute min','f1'),('transportation_work_from_home_pct','Work from home','pct'),
('transportation_public_pct','Public transit','pct'),('occupation_white_collar_pct','White-collar','pct'),
('crime_index','Crime index','int'),('air_pollution_index','Air pollution index','int'),('area_sq_mi','Area sq mi','f2')]
COLS = [c for c, _, _ in CUR]
LEVELS = {'m': 'neighborhood_lev_m', 'n': 'neighborhood_lev_n',
          'b': 'neighborhood_lev_b', 's': 'neighborhood_lev_s'}

def num(x):
    if x is None: return None
    x = str(x).strip().replace(',', '')
    if x == '' or x.lower() in ('na', 'nan', 'null'): return None
    try: return float(x)
    except ValueError: return None

def round_coords(o, nd=5):
    if isinstance(o, float): return round(o, nd)
    if isinstance(o, (list, tuple)): return [round_coords(x, nd) for x in o]
    return o

def main():
    conn = psycopg2.connect(host=os.environ['POSTGRES_SERVER'], port=os.environ['POSTGRES_PORT'],
        user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD'],
        dbname=os.environ['POSTGRES_DB'], connect_timeout=30)
    cur = conn.cursor()
    sel = "n.name, n.id, n.incplace, n.geometry::text, " + ", ".join("s." + c for c in COLS)
    for short, gt in LEVELS.items():
        cur.execute(f"""select {sel} from attom.neighborhood n
            join attom.neighborhood_stats s on s.geo_id=n.id
            where s.geo_type=%s order by n.name""", (gt,))
        rows = cur.fetchall()
        geoms, props = [], []
        for r in rows:
            try: g = shape(json.loads(r[3]))
            except Exception: continue
            p = {'name': r[0], 'id': r[1], 'city': r[2]}
            for (c, _, _), v in zip(CUR, r[4:]): p[c] = num(v)
            geoms.append(g); props.append(p)
        gdf = gpd.GeoDataFrame(props, geometry=geoms, crs=4326)
        gdf['geometry'] = gdf['geometry'].simplify(0.0002 if short == 's' else 0.0001, preserve_topology=True)
        fc = {'type': 'FeatureCollection', 'features': []}
        for _, row in gdf.iterrows():
            if row.geometry.is_empty: continue
            pr = {k: (None if (isinstance(v, float) and v != v) else v) for k, v in row.drop('geometry').items()}
            fc['features'].append({'type': 'Feature', 'properties': pr,
                                   'geometry': round_coords(mapping(row.geometry))})
        path = GIS / f'sd_attom_nbhd_{short}.geojson'
        path.write_text(json.dumps(fc, separators=(',', ':')))
        print(f"{gt:22s} -> {path.name}  ({path.stat().st_size/1024:.0f} KB, {len(fc['features'])} feats)")
    cur.close(); conn.close()

if __name__ == '__main__':
    main()
