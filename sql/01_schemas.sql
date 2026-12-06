CREATE EXTENSION postgis;

CREATE SCHEMA raw;
CREATE SCHEMA clean;
CREATE SCHEMA modelo;

SELECT postgis_full_version();