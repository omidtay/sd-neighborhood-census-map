#!/usr/bin/env python3
"""Point-in-polygon join every listing -> its census tract -> data/listing_census_tract.parquet.

Input: a listings parquet with columns listing_key, latitude, longitude.
Set its path via env LISTINGS_PARQUET (the repo default sd_2020_v4 is 128 MB and NOT shipped here).
Uses the full-resolution TIGER shapefile (downloaded) for an accurate join.
"""
import io, os, zipfile, pathlib, tempfile, urllib.request
import pandas as pd, geopandas as gpd
from shapely.geometry import Point

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'; DATA.mkdir(exist_ok=True)
LISTINGS = os.environ.get('LISTINGS_PARQUET', '')
URL = "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_06_tract_500k.zip"

def main():
    if not LISTINGS or not pathlib.Path(LISTINGS).exists():
        raise SystemExit("Set LISTINGS_PARQUET to a parquet with listing_key, latitude, longitude.")
    df = pd.read_parquet(LISTINGS, columns=['listing_key', 'latitude', 'longitude']).reset_index(drop=True)
    ok = df['latitude'].between(0, 90) & df['longitude'].between(-180, 0)

    data = urllib.request.urlopen(URL, timeout=90).read()
    with tempfile.TemporaryDirectory() as td:
        zipfile.ZipFile(io.BytesIO(data)).extractall(td)
        shp = next(pathlib.Path(td).glob("*.shp"))
        tr = gpd.read_file(shp)[['GEOID', 'NAME', 'NAMELSAD', 'COUNTYFP', 'STATEFP', 'geometry']].to_crs(3310)

    pts = gpd.GeoDataFrame(df.loc[ok, ['listing_key']].copy(),
        geometry=[Point(xy) for xy in zip(df.loc[ok, 'longitude'], df.loc[ok, 'latitude'])],
        crs=4326).to_crs(3310)
    j = gpd.sjoin(pts, tr, how='left', predicate='within')
    j = j[~j.index.duplicated(keep='first')]
    unm = j['GEOID'].isna()
    if unm.any():
        near = gpd.sjoin_nearest(pts.loc[unm.values], tr, how='left', max_distance=150, distance_col='d')
        near = near[~near.index.duplicated(keep='first')]; got = near['GEOID'].notna()
        for c in ['GEOID', 'NAME', 'NAMELSAD', 'COUNTYFP', 'STATEFP']:
            j.loc[near.index[got], c] = near.loc[got, c]

    out = df.copy()
    for src, dst in [('GEOID', 'tract_geoid'), ('NAME', 'tract'), ('NAMELSAD', 'tract_name'),
                     ('COUNTYFP', 'county_fips'), ('STATEFP', 'state_fips')]:
        out[dst] = j[src]
    out['match_type'] = out['tract_geoid'].notna().map({True: 'within', False: 'unmatched'})
    out.loc[df['latitude'].isna() | df['longitude'].isna(), 'match_type'] = 'no_coords'
    dst = DATA / 'listing_census_tract.parquet'
    out.to_parquet(dst, index=False)
    print(f"wrote {dst}  ({len(out):,} rows, matched {out['tract_geoid'].notna().mean()*100:.2f}%)")

if __name__ == '__main__':
    main()
