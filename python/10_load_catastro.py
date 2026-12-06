import os
import pandas as pd
import geopandas as gpd
from pyogrio import read_dataframe
from sqlalchemy import create_engine

# Conexión a la base de datos (la contraseña viene de la variable de entorno)
PASSWORD = "1234"
engine = create_engine(
    f"postgresql+psycopg2://postgres:{PASSWORD}@localhost:5432/vivienda_sevilla"
)

RUTA = "..\data\catastro\A.ES.SDGC.BU.41900"

# 1) Edificios: nos quedamos con las columnas necesarias
edif = gpd.read_file(f"{RUTA}.building.gml")
edif = edif[["reference", "beginning", "currentUse",
             "numberOfDwellings", "value", "geometry"]].copy()

# Año de construcción: primeros 4 caracteres de la fecha (que viene como texto)
edif["anio"] = pd.to_numeric(edif["beginning"].astype(str).str[:4], errors="coerce")
edif["n_viviendas"] = pd.to_numeric(edif["numberOfDwellings"], errors="coerce")
edif["superficie_m2"] = pd.to_numeric(edif["value"], errors="coerce")
edif = edif.rename(columns={"reference": "referencia", "currentUse": "uso"})
edif = edif[["referencia", "uso", "anio", "n_viviendas", "superficie_m2", "geometry"]]
edif.to_postgis("catastro_edificios", engine, schema="raw", if_exists="replace", index=False)
print("edificios:", len(edif))

# 2) Partes de edificio: solo el número de plantas, sin geometría
partes = read_dataframe(f"{RUTA}.buildingpart.gml", read_geometry=False,
                        columns=["localId", "numberOfFloorsAboveGround"])
# La referencia del edificio es el localId sin el sufijo "_partN"
partes["referencia"] = partes["localId"].str.replace(r"_part\d+$", "", regex=True)
partes["plantas"] = pd.to_numeric(partes["numberOfFloorsAboveGround"], errors="coerce")
partes[["referencia", "plantas"]].to_sql(
    "catastro_partes", engine, schema="raw", if_exists="replace",
    index=False, chunksize=50000)
print("partes:", len(partes))