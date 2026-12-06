import geopandas as gpd

gdf = gpd.read_file("..\data\SECC_CE_20210101_INE_WM\SECC_CE_20210101_INE_WM.shp")
print(gdf.columns.tolist())
print(gdf.crs)
print(len(gdf))
print(gdf.head(3))