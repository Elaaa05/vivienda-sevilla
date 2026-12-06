import glob
import geopandas as gpd

# Buscar los ficheros GML descomprimidos de edificios
ficheros = glob.glob(r"..\data\catastro\**\*.gml", recursive=True)
print(ficheros)

for f in ficheros:
    gdf = gpd.read_file(f)
    print("\n", f)
    print(len(gdf), "elementos | CRS:", gdf.crs)
    print(gdf.columns.tolist())
    print(gdf.head(3).T)