#!/usr/bin/env python3
"""Download US Census TIGER tracts and write gis/sd_census_tracts.geojson (San Diego County, 06073).

No DB needed — pulls the public Census cartographic boundary file over HTTP.
"""
import io, json, zipfile, pathlib, urllib.request, tempfile
import geopandas as gpd
from shapely.geometry import mapping

ROOT = pathlib.Path(__file__).resolve().parent.parent
GIS = ROOT / 'gis'; GIS.mkdir(exist_ok=True)
URL = "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_06_tract_500k.zip"

def round_coords(o, nd=5):
    if isinstance(o, float): return round(o, nd)
    if isinstance(o, (list, tuple)): return [round_coords(x, nd) for x in o]
    return o

def main():
    print("downloading", URL)
    data = urllib.request.urlopen(URL, timeout=90).read()
    with tempfile.TemporaryDirectory() as td:
        zipfile.ZipFile(io.BytesIO(data)).extractall(td)
        shp = next(pathlib.Path(td).glob("*.shp"))
        gdf = gpd.read_file(shp)
    sd = gdf[gdf['COUNTYFP'] == '073'].copy().to_crs(4326)
    sd['area_sqmi'] = (sd['ALAND'].astype(float) / 2589988.11).round(3)
    sd['geometry'] = sd['geometry'].simplify(0.0001, preserve_topology=True)
    fc = {'type': 'FeatureCollection', 'features': []}
    for _, r in sd.iterrows():
        if r.geometry.is_empty: continue
        fc['features'].append({'type': 'Feature',
            'properties': {'geoid': r['GEOID'], 'tract': r['NAME'],
                           'name': r['NAMELSAD'], 'area_sqmi': r['area_sqmi']},
            'geometry': round_coords(mapping(r.geometry))})
    out = GIS / 'sd_census_tracts.geojson'
    out.write_text(json.dumps(fc, separators=(',', ':')))
    print(f"wrote {out}  ({out.stat().st_size/1024:.0f} KB, {len(fc['features'])} tracts)")

if __name__ == '__main__':
    main()
