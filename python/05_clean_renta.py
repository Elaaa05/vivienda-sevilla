import re
import pandas as pd

df = pd.read_csv("..\data\INE_renta_sevilla.csv", sep=";", encoding="latin-1", dtype=str)

# 1) Solo indicador y año, y solo columnas a nivel de secciones
df = df[(df["Indicadores de renta media y mediana"] == "Renta neta media por persona")
        & (df["Periodo"] == "2024")
        & (df["Secciones"].notna())]

# 2) Extraemos el codigo de seccion de 10-digitos
df["cusec"] = df["Secciones"].str.extract(r"(\d{10})")[0]

# 3) Dejamos solo Sevilla 
df = df[df["cusec"].str.startswith("41091", na=False)]

# 4) Convierte "11.297" a 11297 
df["renta_media"] = (df["Total"].str.replace(".", "", regex=False)
                                .str.replace(",", ".", regex=False))
df["renta_media"] = pd.to_numeric(df["renta_media"], errors="coerce")

out = df[["cusec", "renta_media"]]
out.to_csv("..\data\INE_renta_sevilla.csv", index=False)

print(len(out), "sections")
print(out["renta_media"].isna().sum(), "without value")
print(out["renta_media"].describe())
print(out.head())