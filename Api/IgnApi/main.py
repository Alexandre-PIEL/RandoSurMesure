import geopandas as gpd
import rioxarray
from shapely.geometry import Point
import pyproj
from pathlib import Path

def load_shapefile(shapefile_path):
    return gpd.read_file(shapefile_path)

def transform_coordinates(lat, lon, target_crs):
    wgs84_crs = pyproj.CRS("EPSG:4326")
    transformer = pyproj.Transformer.from_crs(wgs84_crs, target_crs, always_xy=True)
    return transformer.transform(lon, lat)

def find_tile_name(gdf, point):
    return gdf[gdf.geometry.contains(point)].iloc[0].NOM_DALLE + ".asc"

def get_elevation(tile_path, x, y):
    ds = rioxarray.open_rasterio(tile_path)
    return round(float(ds.sel(x=x, y=y, method="nearest")), 1)

if __name__ == "__main__":
    gdf = load_shapefile("/home/alexandre/Documents/RandoSurMesure/RandoSurMesure/Api/IgnApi/res/mnt/RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D029_2022-10-14/RGEALTI/3_SUPPLEMENTS_LIVRAISON_2022-12-00129/RGEALTI_MNT_5M_ASC_LAMB93_IGN69_D029/dalles.shp")
    lat, lon = 48.4904248, -4.0224759
    x, y = transform_coordinates(lat, lon, gdf.crs)
    point = Point(x, y)
    tile_name = find_tile_name(gdf, point)
    tile_path = "/home/alexandre/Documents/RandoSurMesure/RandoSurMesure/Api/IgnApi/res/mnt/RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D029_2022-10-14/RGEALTI/1_DONNEES_LIVRAISON_2022-12-00129/RGEALTI_MNT_5M_ASC_LAMB93_IGN69_D029/" + tile_name
    elevation = get_elevation(tile_path, x, y)
    print(f"Elevation of point [lat={lat}, lon={lon}] : {elevation} m")
