CREATE TABLE clean.secciones AS
SELECT "CUSEC" AS cusec,
       "NMUN" AS municipio,
       ST_Multi(ST_Transform(geometry, 25830))::geometry(MultiPolygon, 25830) AS geom
FROM raw.secciones;

CREATE INDEX secciones_geom_idx ON clean.secciones USING GIST (geom);

SELECT COUNT(*) AS secciones,
       COUNT(p."CUSEC") AS con_fila_serpavi,
       COUNT(p."ALQM2_LV_M_VC_24") AS con_alquiler
FROM clean.secciones c
LEFT JOIN raw.serpavi_sevilla p ON p."CUSEC" = c.cusec;

SELECT DISTINCT ST_SRID(geom) FROM clean.secciones;