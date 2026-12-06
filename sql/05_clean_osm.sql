-- Paradas de transporte en EPSG:25830
CREATE TABLE clean.paradas AS
SELECT tipo, ST_Transform(geometry, 25830)::geometry(Point, 25830) AS geom
FROM raw.osm_paradas;

-- Servicios (sanidad, educación, comercio) en EPSG:25830
CREATE TABLE clean.servicios AS
SELECT tipo, ST_Transform(geometry, 25830)::geometry(Point, 25830) AS geom
FROM raw.osm_servicios;

-- Zonas verdes en EPSG:25830 (ST_MakeValid repara polígonos defectuosos de OSM)
CREATE TABLE clean.verde AS
SELECT tipo,
       ST_Multi(ST_MakeValid(ST_Transform(geometry, 25830)))::geometry(MultiPolygon, 25830) AS geom
FROM raw.osm_verde;

-- Índices espaciales para acelerar las consultas posteriores
CREATE INDEX ON clean.paradas   USING GIST (geom);
CREATE INDEX ON clean.servicios USING GIST (geom);
CREATE INDEX ON clean.verde     USING GIST (geom);

-- Comprobación: número de elementos por capa
SELECT 'paradas' AS capa, COUNT(*) FROM clean.paradas
UNION ALL SELECT 'servicios', COUNT(*) FROM clean.servicios
UNION ALL SELECT 'verde', COUNT(*) FROM clean.verde;