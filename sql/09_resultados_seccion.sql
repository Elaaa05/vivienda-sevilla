
DROP TABLE IF EXISTS modelo.resultados_seccion;

CREATE TABLE modelo.resultados_seccion AS
SELECT f.cusec,
       substr(f.cusec, 6, 2)                                       AS distrito,
       f.n_testigos,
       f.alquiler_m2                                               AS alquiler_real,
       p.alquiler_pred                                             AS alquiler_estimado,
       p.alquiler_pred_cv                                          AS alquiler_estimado_cv,
       f.alquiler_m2 - p.alquiler_pred_cv                          AS residuo,
       100 * (f.alquiler_m2 - p.alquiler_pred_cv) / f.alquiler_m2  AS error_pct,
       p.modelo,
       f.geom
FROM modelo.features_seccion f
LEFT JOIN raw.predicciones p ON p.cusec = f.cusec;

ALTER TABLE modelo.resultados_seccion ADD PRIMARY KEY (cusec);
CREATE INDEX resultados_geom_idx ON modelo.resultados_seccion USING GIST (geom);

-- VACUUM no se puede ejecutar dentro de un script de varias sentencias:
-- ejecutar esta línea aparte, sola, cuando termine lo anterior.
VACUUM ANALYZE modelo.resultados_seccion;


-- ---------------------------------------------------------------------------
-- COMPROBACIONES (ejecutar una a una)
-- ---------------------------------------------------------------------------

-- 1) Recuentos. Esperado: 532 / 500 / 532 / 500
SELECT COUNT(*)                  AS secciones,
       COUNT(alquiler_real)      AS con_alquiler_real,
       COUNT(alquiler_estimado)  AS con_estimado,
       COUNT(residuo)            AS con_residuo
FROM modelo.resultados_seccion;

-- 2) Errores globales. Deben coincidir con los del compañero:
--    RMSE 1,14 y MAE 0,90 (si no coinciden, los datos de partida no son los mismos)
SELECT ROUND(sqrt(avg(residuo ^ 2))::numeric, 2) AS rmse,
       ROUND(avg(abs(residuo))::numeric, 2)      AS mae,
       ROUND(avg(residuo)::numeric, 2)           AS sesgo_medio,
       ROUND(min(residuo)::numeric, 2)           AS residuo_min,
       ROUND(max(residuo)::numeric, 2)           AS residuo_max
FROM modelo.resultados_seccion;

-- 3) Errores por distrito. Deben coincidir con resultados/metricas_por_distrito.csv
--    (por ejemplo, distrito 01: 47 secciones, RMSE 0,84, sesgo +0,18)
SELECT distrito,
       COUNT(residuo)                               AS secciones,
       ROUND(sqrt(avg(residuo ^ 2))::numeric, 2)    AS rmse,
       ROUND(avg(residuo)::numeric, 2)              AS sesgo
FROM modelo.resultados_seccion
WHERE residuo IS NOT NULL
GROUP BY distrito
ORDER BY distrito;

-- 4) Sistema de referencia de la geometría. Esperado: 25830
SELECT Find_SRID('modelo', 'resultados_seccion', 'geom');