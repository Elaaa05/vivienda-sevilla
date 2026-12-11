# Resumen del modelo de predicción del alquiler

El script es `python/20_modelo.py`. Se ejecuta desde la carpeta `python/` y tarda unos 2 minutos. Lee `data/features_seccion.csv`, guarda las predicciones en `data/predicciones_modelo.csv` y deja las tablas y figuras en `resultados/`.

## Datos y validación

- Para entrenar y evaluar se usan las 500 secciones con alquiler. Las 32 sin alquiler solo se predicen al final.
- Se usan las 9 variables de la parte GIS. No se usan `x` e `y`, porque el modelo memorizaría zonas, ni `n_testigos`, que mide la fiabilidad del dato.
- Hay 11 secciones con alquiler pero sin renta. Su renta se rellena con la mediana dentro del Pipeline, para no usar información de los datos de validación. Quitarlas da el mismo error (RMSE 1,14 en los dos casos), así que se dejan.
- La validación es espacial, con `LeaveOneGroupOut` por distrito: hay 11 pliegues y en cada uno se predice un distrito con un modelo entrenado sin él.

## Comparación de modelos

| Modelo | RMSE | MAE | R² | Mejora del RMSE frente a la media |
|---|---|---|---|---|
| Media (línea base) | 1,63 | 1,34 | −0,11 | — |
| Regresión solo con la renta | 1,43 | 1,17 | 0,15 | 12,5 % |
| Ridge | 1,20 | 0,98 | 0,39 | 26,3 % |
| **Random Forest** | **1,14** | **0,90** | **0,46** | **30,2 %** |
| Gradient Boosting | 1,15 | 0,91 | 0,44 | 29,3 % |

Los errores están en €/m² y se calculan con las predicciones de los 11 pliegues juntas. Los hiperparámetros se eligieron con una búsqueda pequeña dentro de la misma validación.

Con pesos (`n_testigos`) los tres modelos empeoran: Random Forest, por ejemplo, pasa de 1,14 a 1,19. Por eso no se usan. Seguramente se debe a que las secciones con más testigos son las céntricas y caras, y con los pesos el modelo se centra en ellas.

**El modelo elegido es Random Forest** (`max_features=0.5`, `min_samples_leaf=5`), porque es el de menor error. Gradient Boosting queda muy cerca, y Ridge, que es lineal, queda algo peor.

Con una validación aleatoria normal el resultado parece mejor (R² 0,58 y RMSE 1,01), pero es engañoso, porque el modelo entrena con secciones vecinas de las que luego predice.

## Resultados por distrito

| Distrito | RMSE | MAE | R² | Sesgo (real − predicho) |
|---|---|---|---|---|
| 01 Casco Antiguo | 0,84 | 0,62 | −0,17 | +0,18 |
| 02 Macarena | 1,34 | 1,12 | −0,52 | −0,87 |
| 03 Nervión | 1,30 | 1,02 | −0,17 | +0,56 |
| 04 Cerro-Amate | 1,10 | 0,88 | 0,28 | −0,11 |
| 05 Sur | 1,23 | 0,98 | 0,27 | +0,54 |
| 06 Triana | 1,03 | 0,79 | 0,06 | +0,55 |
| 07 Norte | 0,93 | 0,72 | −0,11 | −0,21 |
| 08 San Pablo-Santa Justa | 0,94 | 0,74 | 0,29 | −0,13 |
| 09 Este-Alcosa-Torreblanca | 1,28 | 1,05 | −0,18 | −0,51 |
| 10 Bellavista-La Palmera | 1,28 | 1,08 | −0,83 | +0,75 |
| 11 Los Remedios | 1,07 | 0,93 | −1,67 | −0,69 |
| **Media** | **1,12** | **0,90** | **−0,25** | |

El R² de cada distrito sale negativo en 7 de 11 aunque el global sea 0,46. Es porque dentro de un distrito el alquiler varía poco y cualquier error pesa mucho. Por eso, por pliegue, nos fijamos en el RMSE y el MAE.

## Importancia de las variables

Se calculó por permutación con el modelo final: es lo que sube el RMSE (en €/m²) al desordenar cada variable.

| Variable | Aumento del RMSE |
|---|---|
| dist_centro | 0,71 |
| edad_media_edif | 0,28 |
| renta_media | 0,23 |
| plantas_media | 0,15 |
| n_servicios_500m | 0,07 |
| densidad_edif | 0,06 |
| n_paradas_500m | 0,05 |
| pct_verde | 0,04 |
| dist_parada | 0,03 |

- **La distancia al centro es la que más pesa,** seguida de la edad de los edificios y la renta.
- **Servicios y densidad salen bajas,** aunque se relacionan con el alquiler. Están muy correlacionadas con la distancia al centro (−0,78 y −0,51), así que el modelo ya tiene esa información.
- **La distancia a la parada es la que menos aporta,** porque en la ciudad hay paradas casi en todas partes.

## Dónde falla más

- **En la periferia:** el error medio es de 0,81 €/m² a menos de 2 km del centro y de 1,08 a más de 5 km.
- **En las secciones con pocos testigos (10 a 19):** el error medio es de 1,18 y el modelo se pasa 0,87 de media. Son secciones baratas y alejadas del centro, y su mediana es menos fiable.
- **Por distritos:** el error va en una misma dirección. En Macarena, Este y Los Remedios el modelo se pasa, y en Nervión, Sur, Triana y Bellavista se queda corto. Por eso es de esperar que el índice de Moran de los residuos salga significativo.
- **En los extremos:** los suaviza. Predice entre 6,8 y 11,1 €/m², cuando el alquiler real va de 4,6 a 13,4.

## Predicciones

`data/predicciones_modelo.csv` tiene 532 filas con estas columnas:

- **`cusec`:** código de la sección.
- **`alquiler_pred`:** predicción del modelo final para todas las secciones.
- **`alquiler_pred_cv`:** predicción fuera de muestra. Está vacía en las 32 secciones sin alquiler.
- **`modelo`:** nombre del modelo usado.

Los residuos y el índice de Moran se calculan con `alquiler_pred_cv`. Con `alquiler_pred` el error sale demasiado bajo (0,69 frente a 1,14), porque el modelo ya ha visto esas secciones.

## Limitaciones

- El modelo explica algo menos de la mitad de la variación (R² 0,46). Faltan datos de las propias viviendas, como el tamaño o el estado.
- Las secciones periféricas son muy grandes y sus variables quedan diluidas.
- Con pocos testigos, el dato de SERPAVI es poco fiable.
- Los hiperparámetros se eligieron con la misma validación con la que se evalúa, así que las métricas pueden ser algo optimistas.
- La importancia se calculó con los datos de entrenamiento, así que sus valores salen algo altos. Lo que cuenta es el orden.

## Figuras (`resultados/figuras/`)

- `01_distribucion_alquiler.png`: histograma del alquiler.
- `02_correlaciones.png`: correlaciones de Spearman.
- `03_real_vs_predicho.png`: alquiler real frente a predicho.
- `04_residuos.png`: histograma de residuos.
- `05_error_por_distrito.png`: RMSE por distrito.
- `06_importancia_variables.png`: importancia de las variables.
