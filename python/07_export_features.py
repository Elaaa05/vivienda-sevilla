import os
import pandas as pd
from sqlalchemy import create_engine

PASSWORD = "1234"
engine = create_engine(
    f"postgresql+psycopg2://postgres:{PASSWORD}@localhost:5432/vivienda_sevilla"
)

sql = """
SELECT cusec,
       substr(cusec, 6, 2) AS distrito,
       alquiler_m2, n_testigos, renta_media,
       ST_X(ST_Centroid(geom)) AS x,
       ST_Y(ST_Centroid(geom)) AS y
FROM modelo.features_seccion
ORDER BY cusec
"""
df = pd.read_sql(sql, engine)
df.to_csv(r"..\data\features_seccion.csv", index=False)
print(len(df), "rows exported")