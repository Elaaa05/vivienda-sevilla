import os
import pandas as pd
from sqlalchemy import create_engine

PASSWORD = "1234"
engine = create_engine(
    f"postgresql+psycopg2://postgres:{PASSWORD}@localhost:5432/vivienda_sevilla"
)

renta = pd.read_csv("..\data\INE_renta_sevilla.csv", dtype={"cusec": str})
renta.to_sql("renta_sevilla", engine, schema="raw", if_exists="replace", index=False)
print("loaded", len(renta), "rows")