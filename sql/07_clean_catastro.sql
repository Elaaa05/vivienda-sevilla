-- Edificios con geometría válida y MultiPolygon (EPSG:25830)
CREATE TABLE clean.edificios AS
SELECT referencia, uso, anio::int AS anio, n_viviendas, superficie_m2,
       ST_Multi(ST_CollectionExtract(ST_MakeValid(geometry), 3))::geometry(MultiPolygon, 25830) AS geom
FROM raw.catastro_edificios;

CREATE INDEX ON clean.edificios USING GIST (geom);

-- Máximo de plantas por edificio (un edificio puede tener varias partes)
CREATE TABLE clean.plantas AS
SELECT referencia, MAX(plantas) AS plantas
FROM raw.catastro_partes
GROUP BY referencia;

CREATE INDEX ON clean.plantas (referencia);

-- Años más frecuentes (detecta años "por defecto")
SELECT anio, COUNT(*) FROM clean.edificios
WHERE anio IS NOT NULL GROUP BY anio ORDER BY COUNT(*) DESC LIMIT 10;

-- Calidad general
SELECT COUNT(*) AS total,
       COUNT(*) FILTER (WHERE anio IS NULL) AS sin_anio,
       COUNT(*) FILTER (WHERE anio < 1700 OR anio > 2026) AS anio_invalido,
       COUNT(*) FILTER (WHERE uso = '1_residential') AS residenciales,
       (SELECT COUNT(*) FROM clean.plantas WHERE plantas IS NOT NULL) AS con_plantas
FROM clean.edificios;