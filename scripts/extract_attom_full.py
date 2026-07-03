#!/usr/bin/env python3
"""Export the FULL ATTOM neighborhood dataset (all 620 stat columns, all 4 levels, 13,321 rows)
-> data/attom_neighborhood_full.parquet.  Geometry lives in the per-level gis/*.geojson (join on `id`).

Needs DB creds in ../.env (POSTGRES_*). See .env.example.
"""
import os, pathlib
import psycopg2, pandas as pd
from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parent.parent
load_dotenv(ROOT / '.env')
DATA = ROOT / 'data'; DATA.mkdir(exist_ok=True)
META = {'name', 'id', 'city', 'county', 'state', 'metro', 'level', 'geo_id', 'geo_nm'}

def main():
    conn = psycopg2.connect(host=os.environ['POSTGRES_SERVER'], port=os.environ['POSTGRES_PORT'],
        user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD'],
        dbname=os.environ['POSTGRES_DB'], connect_timeout=30)
    df = pd.read_sql("""select n.name, n.id, n.incplace as city, n.county, n.state, n.metro, s.*
        from attom.neighborhood n join attom.neighborhood_stats s on s.geo_id=n.id""", conn)
    conn.close()
    df = df.drop(columns=[c for c in ['row_id'] if c in df.columns]).rename(columns={'geo_type': 'level'})
    for c in df.columns:
        if c not in META:
            df[c] = pd.to_numeric(df[c], errors='coerce')
    out = DATA / 'attom_neighborhood_full.parquet'
    df.to_parquet(out, index=False)
    print(f"wrote {out}  ({len(df):,} rows x {len(df.columns)} cols, {out.stat().st_size/1e6:.1f} MB)")
    print("levels:", df['level'].value_counts().to_dict())

if __name__ == '__main__':
    main()
