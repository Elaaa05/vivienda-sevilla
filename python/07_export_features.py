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
       dist_centro, dist_parada, n_paradas_500m, n_servicios_500m, pct_verde,
       densidad_edif, edad_media_edif, plantas_media,
       ST_X(ST_Centroid(geom)) AS x,
       ST_Y(ST_Centroid(geom)) AS y
FROM modelo.features_seccion
ORDER BY cusec
"""

df = pd.read_sql(sql, engine)
df.to_csv(r"..\data\features_seccion.csv", index=False)
print(len(df), "rows exported")