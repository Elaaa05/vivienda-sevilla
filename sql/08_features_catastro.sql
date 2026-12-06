-- Nuevas columnas
ALTER TABLE modelo.features_seccion
    ADD COLUMN densidad_edif    double precision,
    ADD COLUMN edad_media_edif  double precision,
    ADD COLUMN plantas_media    double precision;

-- Cada edificio se asigna a la sección que contiene su punto interior
CREATE TABLE clean.edif_seccion AS
SELECT c.cusec, e.referencia, e.uso, e.anio, ST_Area(e.geom) AS huella, p.plantas
FROM clean.edificios e
JOIN clean.secciones c ON ST_Within(ST_PointOnSurface(e.geom), c.geom)
LEFT JOIN clean.plantas p ON p.referencia = e.referencia;

-- Porcentaje de la sección ocupado por huellas de edificios
UPDATE modelo.features_seccion f
SET densidad_edif = 100 * s.huella / ST_Area(f.geom)
FROM (SELECT cusec, SUM(huella) AS huella FROM clean.edif_seccion GROUP BY cusec) s
WHERE f.cusec = s.cusec;

-- Secciones sin edificios: densidad 0
UPDATE modelo.features_seccion SET densidad_edif = 0 WHERE densidad_edif IS NULL;

-- Edad media y plantas medias (solo edificios residenciales; edad respecto a 2024)
UPDATE modelo.features_seccion f
SET edad_media_edif = a.edad, plantas_media = a.plantas
FROM (
    SELECT cusec,
           AVG(GREATEST(2024 - anio, 0)) FILTER (WHERE anio BETWEEN 1700 AND 2026) AS edad,
           AVG(plantas) AS plantas
    FROM clean.edif_seccion
    WHERE uso = '1_residential'
    GROUP BY cusec
) a
WHERE f.cusec = a.cusec;

-- Comprobación
SELECT COUNT(*) AS secciones,
       COUNT(densidad_edif) AS n_densidad,
       COUNT(edad_media_edif) AS n_edad,
       COUNT(plantas_media) AS n_plantas,
       ROUND(AVG(densidad_edif)::numeric, 1) AS media_densidad,
       ROUND(AVG(edad_media_edif)::numeric, 1) AS media_edad,
       ROUND(AVG(plantas_media)::numeric, 1) AS media_plantas
FROM modelo.features_seccion;