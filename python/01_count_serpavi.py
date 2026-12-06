import pandas as pd

ruta = r"C:\Users\Ela labidi\Desktop\Cuarto curso\SIE\Proyecto\vivienda-sevilla\data\datosalquiler.xlsx"

xls = pd.ExcelFile(ruta)
df = pd.read_excel(ruta, sheet_name="Secciones censales", dtype={"CUSEC": str})
df["CUSEC"] = df["CUSEC"].str.strip().str.zfill(10)

sev = df[df["CUSEC"].str.startswith("41091")]
cols = ["CUSEC", "CUMUN", "LITMUN",
        "BI_ALVHEPCO_TVC_24", "ALQM2_LV_M_VC_24", "ALQM2_LV_25_VC_24",
        "ALQM2_LV_75_VC_24", "SLVM2_M_VC_24"]
sev[cols].to_csv(
    r"C:\Users\Ela labidi\Desktop\Cuarto curso\SIE\Proyecto\vivienda-sevilla\data\serpavi_sevilla.csv",
    index=False
)
print("saved", len(sev))