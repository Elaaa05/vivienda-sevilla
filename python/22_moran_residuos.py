# Autocorrelación espacial de los residuos: índice de Moran global y local (LISA).
# Se ejecuta desde la carpeta raíz del proyecto:
#   python python/22_moran_residuos.py
# Requisitos: pip install libpysal esda

import os
import numpy as np
import pandas as pd
import geopandas as gpd
from libpysal import weights
from esda.moran import Moran, Moran_Local
from sqlalchemy import create_engine, text

# Conexión a la base de datos (la contraseña viene de la variable de entorno)
PASSWORD = "1234"
engine = create_engine(
    f"postgresql+psycopg2://postgres:{PASSWORD}@localhost:5432/vivienda_sevilla"
)

# Solo las secciones con residuo (las 500 con alquiler real)
gdf = gpd.read_postgis(
    "SELECT cusec, alquiler_real, residuo, geom "
    "FROM modelo.resultados_seccion WHERE residuo IS NOT NULL",
    engine, geom_col="geom")
print("Secciones con residuo:", len(gdf))

# Vecinos: los k más próximos según los centroides. Se usa este criterio y no
# la contigüidad porque en Sevilla hay secciones aisladas sin vecinas
centroides = np.column_stack([gdf.geometry.centroid.x, gdf.geometry.centroid.y])
residuo = gdf["residuo"].to_numpy()
alquiler = gdf["alquiler_real"].to_numpy()


def pesos_knn(k):
    w = weights.KNN.from_array(centroides, k=k)
    w.transform = "r"  # estandarizar por filas
    return w


# 1) Moran global con varios k, para comprobar que el resultado no depende del k
print("\nMoran global (999 permutaciones)")
for k in (5, 8, 12):
    w = pesos_knn(k)
    np.random.seed(42)
    m_res = Moran(residuo, w, permutations=999)
    np.random.seed(42)
    m_alq = Moran(alquiler, w, permutations=999)
    print(f"k={k:2d} | residuos: I={m_res.I:.3f} p={m_res.p_sim:.3f} z={m_res.z_sim:.2f}"
          f" | alquiler real: I={m_alq.I:.3f} p={m_alq.p_sim:.3f}")

# 2) Moran local (LISA) con k=8: dónde se agrupan los errores
K = 8
w = pesos_knn(K)
np.random.seed(42)
lisa = Moran_Local(residuo, w, permutations=999)

# Cuadrantes: HH = residuos altos rodeados de altos (el modelo se queda corto),
# LL = residuos bajos rodeados de bajos (el modelo se pasa),
# HL y LH = valores atípicos respecto a sus vecinas. "ns" = no significativo (p >= 0,05)
etiquetas = {1: "HH", 2: "LH", 3: "LL", 4: "HL"}
cluster = [etiquetas[q] if p < 0.05 else "ns" for q, p in zip(lisa.q, lisa.p_sim)]

resultado = pd.DataFrame({"cusec": gdf["cusec"], "moran_local": lisa.Is,
                          "p_sim": lisa.p_sim, "cluster": cluster})
print(f"\nMoran local con k={K}:")
print(resultado["cluster"].value_counts().to_string())

# 3) Se guarda y se añade la columna a la tabla de resultados para poder cartografiarla
resultado.to_sql("residuos_lisa", engine, schema="modelo", if_exists="replace", index=False)
with engine.begin() as con:
    con.execute(text("ALTER TABLE modelo.resultados_seccion "
                     "ADD COLUMN IF NOT EXISTS cluster_residuo text"))
    con.execute(text("UPDATE modelo.resultados_seccion r SET cluster_residuo = l.cluster "
                     "FROM modelo.residuos_lisa l WHERE r.cusec = l.cusec"))
print("\nColumna cluster_residuo añadida a modelo.resultados_seccion")