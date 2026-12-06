CREATE TABLE modelo.features_seccion AS
SELECT c.cusec,
       p."ALQM2_LV_M_VC_24"          AS alquiler_m2,
       p."BI_ALVHEPCO_TVC_24"::int   AS n_testigos,
       r.renta_media,
       c.geom
FROM clean.secciones c
LEFT JOIN raw.serpavi_sevilla p ON p."CUSEC" = c.cusec
LEFT JOIN raw.renta_sevilla r  ON r.cusec = c.cusec;

ALTER TABLE modelo.features_seccion ADD PRIMARY KEY (cusec);
CREATE INDEX features_geom_idx ON modelo.features_seccion USING GIST (geom);

SELECT COUNT(*) AS secciones,
       COUNT(alquiler_m2) AS con_alquiler,
       COUNT(renta_media) AS con_renta,
       COUNT(*) FILTER (WHERE alquiler_m2 IS NOT NULL AND renta_media IS NOT NULL) AS con_ambos
FROM modelo.features_seccion;