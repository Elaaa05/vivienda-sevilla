# Modelo para predecir el alquiler (€/m²) de cada sección censal de Sevilla.
# Se ejecuta desde la carpeta python/, igual que los demás scripts.
#
# Entrada: ../data/features_seccion.csv (sale de 07_export_features.py)
# Salida:  ../data/predicciones_modelo.csv (se carga en PostGIS)
#          ../resultados/ (tablas y figuras para la memoria)

import os
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, KFold, LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

os.makedirs("../resultados/figuras", exist_ok=True)

# Las 9 variables de la parte GIS. No usamos x, y (el modelo memorizaría zonas)
# ni n_testigos (indica la fiabilidad del dato, no explica el precio)
VARIABLES = ["renta_media", "dist_centro", "dist_parada", "n_paradas_500m",
             "n_servicios_500m", "pct_verde", "densidad_edif", "edad_media_edif",
             "plantas_media"]

DISTRITOS = {"01": "Casco Antiguo", "02": "Macarena", "03": "Nervión", "04": "Cerro-Amate",
             "05": "Sur", "06": "Triana", "07": "Norte", "08": "San Pablo-Santa Justa",
             "09": "Este-Alcosa-Torreblanca", "10": "Bellavista-La Palmera",
             "11": "Los Remedios"}


def metricas(real, pred):
    return (root_mean_squared_error(real, pred), mean_absolute_error(real, pred),
            r2_score(real, pred))


# 1) Datos: solo se entrena con las 500 secciones que tienen alquiler.
# A las 11 que no tienen renta se les pone la mediana dentro del Pipeline,
# así la mediana se calcula solo con los datos de entrenamiento de cada pliegue
df = pd.read_csv("../data/features_seccion.csv", dtype={"cusec": str, "distrito": str})
entreno = df[df["alquiler_m2"].notna()].reset_index(drop=True)
X = entreno[VARIABLES]
y = entreno["alquiler_m2"]
grupos = entreno["distrito"]
pesos = entreno["n_testigos"]
print("Secciones con alquiler:", len(entreno), "| sin renta:", X["renta_media"].isna().sum())

# 2) Exploración: distribución del alquiler, atípicos y correlaciones
print(y.describe().round(2))
q1, q3 = y.quantile([0.25, 0.75])
atipicos = entreno[(y < q1 - 1.5 * (q3 - q1)) | (y > q3 + 1.5 * (q3 - q1))]
print("Atípicos:\n", atipicos[["cusec", "alquiler_m2", "n_testigos"]])

corr = entreno[["alquiler_m2"] + VARIABLES].corr(method="spearman")
print("Correlación con el alquiler:\n", corr["alquiler_m2"].round(2).sort_values())

plt.figure(figsize=(7, 4))
plt.hist(y, bins=20, edgecolor="white")
plt.xlabel("Alquiler (€/m² al mes)")
plt.ylabel("Número de secciones")
plt.title("Distribución del alquiler por sección")
plt.savefig("../resultados/figuras/01_distribucion_alquiler.png", dpi=150, bbox_inches="tight")
plt.close()

plt.figure(figsize=(8, 7))
plt.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
plt.colorbar()
plt.xticks(range(len(corr)), corr.columns, rotation=90)
plt.yticks(range(len(corr)), corr.columns)
for i in range(len(corr)):
    for j in range(len(corr)):
        plt.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7)
plt.title("Correlaciones de Spearman")
plt.savefig("../resultados/figuras/02_correlaciones.png", dpi=150, bbox_inches="tight")
plt.close()

# 3) Modelos con validación espacial: cada distrito se predice con un modelo
# entrenado sin él (11 pliegues), porque las secciones vecinas se parecen
cv = LeaveOneGroupOut()
resultados = []
modelos_cv = {}

# Líneas base: la media y una regresión solo con la renta
pred = cross_val_predict(DummyRegressor(), X, y, groups=grupos, cv=cv)
resultados.append(["media", "no", "-", *metricas(y, pred)])
base_renta = Pipeline([("imputar", SimpleImputer(strategy="median")),
                       ("modelo", LinearRegression())])
pred = cross_val_predict(base_renta, X[["renta_media"]], y, groups=grupos, cv=cv)
resultados.append(["regresion_renta", "no", "-", *metricas(y, pred)])

# Cada modelo con una búsqueda pequeña de hiperparámetros, sin y con pesos (n_testigos)
modelos = {
    "ridge": (Pipeline([("imputar", SimpleImputer(strategy="median")),
                        ("escalar", StandardScaler()),
                        ("modelo", Ridge())]),
              {"modelo__alpha": [0.1, 1, 10, 100]}),
    "random_forest": (Pipeline([("imputar", SimpleImputer(strategy="median")),
                                ("modelo", RandomForestRegressor(n_estimators=300,
                                                                 random_state=42, n_jobs=-1))]),
                      {"modelo__min_samples_leaf": [1, 3, 5],
                       "modelo__max_features": [0.5, 1.0]}),
    "gradient_boosting": (Pipeline([("imputar", SimpleImputer(strategy="median")),
                                    ("modelo", HistGradientBoostingRegressor(max_iter=200,
                                                                             random_state=42))]),
                          {"modelo__learning_rate": [0.03, 0.1],
                           "modelo__max_depth": [3, None],
                           "modelo__min_samples_leaf": [10, 20]}),
}

for nombre, (pipeline, rejilla) in modelos.items():
    for con_pesos in ["no", "sí"]:
        params = {"modelo__sample_weight": pesos} if con_pesos == "sí" else {}
        busqueda = GridSearchCV(pipeline, rejilla, cv=cv, scoring="neg_root_mean_squared_error")
        busqueda.fit(X, y, groups=grupos, **params)
        pred = cross_val_predict(busqueda.best_estimator_, X, y, groups=grupos, cv=cv,
                                 params=params)
        resultados.append([nombre, con_pesos, str(busqueda.best_params_), *metricas(y, pred)])
        modelos_cv[(nombre, con_pesos)] = (busqueda.best_estimator_, pred)
        print(nombre, "| pesos:", con_pesos, "|", busqueda.best_params_,
              "| RMSE: %.3f" % metricas(y, pred)[0])

tabla = pd.DataFrame(resultados, columns=["modelo", "pesos", "hiperparametros",
                                          "rmse", "mae", "r2"])
tabla["mejora_vs_media_%"] = 100 * (1 - tabla["rmse"] / tabla["rmse"].iloc[0])
print(tabla.round(3).to_string())
tabla.round(4).to_csv("../resultados/comparacion_modelos.csv", index=False)

# Nos quedamos con el de menor RMSE. GridSearchCV ya lo ha reentrenado con
# todas las secciones con alquiler, así que es el modelo final
mejor = tabla.loc[tabla["rmse"].idxmin()]
final, pred_cv = modelos_cv[(mejor["modelo"], mejor["pesos"])]
params = {"modelo__sample_weight": pesos} if mejor["pesos"] == "sí" else {}
print("Modelo elegido:", mejor["modelo"], "| pesos:", mejor["pesos"])

# 4) Análisis del modelo elegido
# 4.1) Métricas en cada distrito (cada distrito es un pliegue)
filas = []
for d in sorted(grupos.unique()):
    m = grupos == d
    rmse, mae, r2 = metricas(y[m], pred_cv[m])
    filas.append([d, DISTRITOS[d], m.sum(), rmse, mae, r2, (y[m] - pred_cv[m]).mean()])
por_distrito = pd.DataFrame(filas, columns=["distrito", "nombre", "secciones",
                                            "rmse", "mae", "r2", "sesgo"])
print(por_distrito.round(2))
print("Media de los pliegues:", por_distrito[["rmse", "mae", "r2"]].mean().round(2).to_dict())
por_distrito.round(4).to_csv("../resultados/metricas_por_distrito.csv", index=False)

# 4.2) Dónde falla más: según la distancia al centro y el número de testigos
errores = entreno.assign(residuo=y - pred_cv)
errores["error"] = errores["residuo"].abs()
errores["zona"] = pd.cut(errores["dist_centro"], [0, 2000, 5000, 20000],
                         labels=["centro (<2 km)", "intermedia (2-5 km)", "periferia (>5 km)"])
errores["testigos"] = pd.cut(errores["n_testigos"], [9, 19, 49, 1000],
                             labels=["10-19", "20-49", "50 o más"])
for col in ["zona", "testigos"]:
    print(errores.groupby(col, observed=True).agg(secciones=("error", "size"),
                                                  mae=("error", "mean"),
                                                  sesgo=("residuo", "mean")).round(2))

# 4.3) Validación aleatoria, para ver cuánto se inflan las métricas sin agrupar
pred_aleatoria = cross_val_predict(final, X, y, cv=KFold(5, shuffle=True, random_state=42),
                                   params=params)
print("Validación espacial:  RMSE %.3f  MAE %.3f  R2 %.3f" % metricas(y, pred_cv))
print("Validación aleatoria: RMSE %.3f  MAE %.3f  R2 %.3f" % metricas(y, pred_aleatoria))

# 4.4) Renta imputada frente a quitar las 11 secciones sin renta
con_renta = X["renta_media"].notna()
params_489 = {"modelo__sample_weight": pesos[con_renta]} if params else {}
pred_489 = cross_val_predict(final, X[con_renta], y[con_renta], groups=grupos[con_renta],
                             cv=cv, params=params_489)
print("RMSE en las 489 con renta -> imputando: %.3f | quitándolas: %.3f"
      % (root_mean_squared_error(y[con_renta], pred_cv[con_renta]),
         root_mean_squared_error(y[con_renta], pred_489)))

# 4.5) Importancia de las variables por permutación (modelo final)
imp = permutation_importance(final, X, y, n_repeats=10, random_state=42,
                             scoring="neg_root_mean_squared_error")
importancia = pd.DataFrame({"variable": VARIABLES, "aumento_rmse": imp.importances_mean,
                            "sd": imp.importances_std}).sort_values("aumento_rmse",
                                                                    ascending=False)
print(importancia.round(3))
importancia.round(4).to_csv("../resultados/importancia_variables.csv", index=False)

# 5) Figuras del modelo
plt.figure(figsize=(6, 6))
plt.scatter(y, pred_cv, s=15, alpha=0.6)
plt.plot([4, 14], [4, 14], color="gray")
plt.xlabel("Alquiler real (€/m²)")
plt.ylabel("Alquiler predicho (€/m²)")
plt.title("Real frente a predicho (validación por distritos)")
plt.savefig("../resultados/figuras/03_real_vs_predicho.png", dpi=150, bbox_inches="tight")
plt.close()

plt.figure(figsize=(7, 4))
plt.hist(y - pred_cv, bins=25, edgecolor="white")
plt.axvline(0, color="black")
plt.xlabel("Residuo: real - predicho (€/m²)")
plt.ylabel("Número de secciones")
plt.title("Histograma de residuos")
plt.savefig("../resultados/figuras/04_residuos.png", dpi=150, bbox_inches="tight")
plt.close()

plt.figure(figsize=(7, 4))
plt.barh(por_distrito["distrito"] + " " + por_distrito["nombre"], por_distrito["rmse"])
plt.gca().invert_yaxis()
plt.xlabel("RMSE (€/m²)")
plt.title("Error por distrito (validación espacial)")
plt.savefig("../resultados/figuras/05_error_por_distrito.png", dpi=150, bbox_inches="tight")
plt.close()

plt.figure(figsize=(7, 4))
plt.barh(importancia["variable"], importancia["aumento_rmse"], xerr=importancia["sd"])
plt.gca().invert_yaxis()
plt.xlabel("Aumento del RMSE al permutar la variable (€/m²)")
plt.title("Importancia de las variables (permutación)")
plt.savefig("../resultados/figuras/06_importancia_variables.png", dpi=150, bbox_inches="tight")
plt.close()

# 6) Predicciones para las 532 secciones
# alquiler_pred: modelo final | alquiler_pred_cv: fuera de muestra (vacía si no hay alquiler)
salida = pd.DataFrame({"cusec": df["cusec"],
                       "alquiler_pred": final.predict(df[VARIABLES]).round(4)})
fuera = pd.DataFrame({"cusec": entreno["cusec"], "alquiler_pred_cv": pred_cv.round(4)})
salida = salida.merge(fuera, on="cusec", how="left")
salida["modelo"] = mejor["modelo"]
salida.to_csv("../data/predicciones_modelo.csv", index=False)
print("Predicciones guardadas:", len(salida), "secciones")
