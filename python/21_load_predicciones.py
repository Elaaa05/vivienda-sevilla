# Carga las predicciones del modelo (CSV del compañero) en la base de datos.
# Se ejecuta desde la carpeta raíz del proyecto, igual que los demás scripts:
#   python python/21_load_predicciones.py

import os
import pandas as pd
from sqlalchemy import create_engine

# Conexión a la base de datos (la contraseña viene de la variable de entorno)
PASSWORD = "1234"
engine = create_engine(
    f"postgresql+psycopg2://postgres:{PASSWORD}@localhost:5432/vivienda_sevilla"
)

# El código de sección se lee como texto para no perder ceros ni añadir decimales
pred = pd.read_csv("..\data\predicciones_modelo.csv", dtype={"cusec": str})

# Comprobaciones antes de cargar: si algo falla, el script se detiene
assert len(pred) == 532, f"Se esperaban 532 filas y hay {len(pred)}"
assert pred["cusec"].is_unique, "Hay códigos de sección repetidos"
assert (pred["cusec"].str.len() == 10).all(), "Hay códigos que no tienen 10 dígitos"
assert pred["cusec"].str.startswith("41091").all(), "Hay códigos que no son de Sevilla"
assert pred["alquiler_pred"].notna().all(), "Faltan valores en alquiler_pred"
print("Secciones sin predicción fuera de muestra:",
      pred["alquiler_pred_cv"].isna().sum(), "(esperado: 32)")

# Se carga tal cual en el esquema raw; los residuos se calculan después con SQL
pred.to_sql("predicciones", engine, schema="raw", if_exists="replace", index=False)
print("Cargadas", len(pred), "predicciones en raw.predicciones")