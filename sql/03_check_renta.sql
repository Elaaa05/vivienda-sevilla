SELECT COUNT(*) AS secciones,
       COUNT(r.cusec) AS con_fila_renta,
       COUNT(r.renta_media) AS con_renta
FROM clean.secciones c
LEFT JOIN raw.renta_sevilla r ON r.cusec = c.cusec;


SELECT r.cusec, r.renta_media
FROM raw.renta_sevilla r
LEFT JOIN clean.secciones c ON c.cusec = r.cusec
WHERE c.cusec IS NULL
ORDER BY r.cusec;

SELECT c.cusec
FROM clean.secciones c
LEFT JOIN raw.renta_sevilla r ON r.cusec = c.cusec
WHERE r.renta_media IS NULL
ORDER BY c.cusec;