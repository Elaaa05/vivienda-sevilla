import os
import pandas as pd
import geopandas as gpd
from sqlalchemy import create_engine

PASSWORD = "1234"
engine = create_engine(
    f"postgresql+psycopg2://postgres:{PASSWORD}@localhost:5432/vivienda_sevilla"
)

# 1) tabla SERPAVI (Sevilla solo, ya filtrado)
serp = pd.read_csv("..\data\serpavi_sevilla.csv", dtype={"CUSEC": str})
serp.to_sql("serpavi_sevilla", engine, schema="raw", if_exists="replace", index=False)

# 2) limites: lee toda españa, quedar con Sevilla solo
gdf = gpd.read_file("..\data\SECC_CE_20210101_INE_WM\SECC_CE_20210101_INE_WM.shp")   
gdf = gdf[gdf["CUSEC"].str.startswith("41091")]
gdf = gdf[["CUSEC", "CUMUN", "NMUN", "geometry"]]
gdf.to_postgis("secciones", engine, schema="raw", if_exists="replace", index=False)

print("cargado", len(serp), "serpavi columnas y", len(gdf), "secciones")