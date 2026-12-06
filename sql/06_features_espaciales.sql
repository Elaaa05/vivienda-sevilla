-- Nuevas columnas de variables espaciales
ALTER TABLE modelo.features_seccion
    ADD COLUMN dist_centro      double precision,
    ADD COLUMN dist_parada      double precision,
    ADD COLUMN n_paradas_500m   integer,
    ADD COLUMN n_servicios_500m integer,
    ADD COLUMN pct_verde        double precision;

-- 1) Distancia (m) del centroide de la sección al centro de Sevilla (Plaza Nueva, aprox.)
UPDATE modelo.features_seccion f
SET dist_centro = ST_Distance(
    ST_Centroid(f.geom),
    ST_Transform(ST_SetSRID(ST_MakePoint(-5.9959, 37.3888), 4326), 25830));

-- 2) Distancia (m) a la parada más cercana (operador KNN <-> con índice espacial)
UPDATE modelo.features_seccion f
SET dist_parada = d.dist
FROM (
    SELECT c.cusec, n.dist
    FROM clean.secciones c
    CROSS JOIN LATERAL (
        SELECT ST_Distance(p.geom, ST_Centroid(c.geom)) AS dist
        FROM clean.paradas p
        ORDER BY p.geom <-> ST_Centroid(c.geom)
        LIMIT 1
    ) n
) d
WHERE f.cusec = d.cusec;

-- 3) Número de paradas y de servicios a menos de 500 m del centroide
UPDATE modelo.features_seccion f
SET n_paradas_500m = (
        SELECT COUNT(*) FROM clean.paradas p
        WHERE ST_DWithin(p.geom, ST_Centroid(f.geom), 500)),
    n_servicios_500m = (
        SELECT COUNT(*) FROM clean.servicios s
        WHERE ST_DWithin(s.geom, ST_Centroid(f.geom), 500));

-- 4) Porcentaje de la sección cubierto por zonas verdes
--    (se unen las zonas verdes de cada sección para no contar dos veces las superpuestas)
UPDATE modelo.features_seccion f
SET pct_verde = v.pct
FROM (
    SELECT c.cusec,
           100 * COALESCE(ST_Area(ST_Intersection(c.geom, ST_Union(g.geom))), 0)
               / ST_Area(c.geom) AS pct
    FROM clean.secciones c
    LEFT JOIN clean.verde g ON ST_Intersects(c.geom, g.geom)
    GROUP BY c.cusec, c.geom
) v
WHERE f.cusec = v.cusec;

-- Comprobación: valores nulos y rangos de cada variable
SELECT COUNT(*) AS secciones,
       COUNT(dist_centro) AS n_dist_centro,
       ROUND(MIN(dist_centro)::numeric) AS min_centro, ROUND(MAX(dist_centro)::numeric) AS max_centro,
       ROUND(MAX(dist_parada)::numeric) AS max_parada,
       MAX(n_paradas_500m) AS max_paradas, MAX(n_servicios_500m) AS max_servicios,
       ROUND(AVG(pct_verde)::numeric, 1) AS media_verde, ROUND(MAX(pct_verde)::numeric, 1) AS max_verde
FROM modelo.features_seccion;

-- Comprobación de nulos en las demás variables espaciales
SELECT COUNT(*) AS secciones,
       COUNT(dist_parada) AS n_dist_parada,
       COUNT(n_paradas_500m) AS n_paradas,
       COUNT(n_servicios_500m) AS n_servicios,
       COUNT(pct_verde) AS n_verde
FROM modelo.features_seccion;