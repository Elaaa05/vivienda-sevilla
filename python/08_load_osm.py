import os
import time
import geopandas as gpd
import osmnx as ox
from sqlalchemy import create_engine, inspect

# Conexión a la base de datos (la contraseña viene de la variable de entorno)
PASSWORD = "1234"
engine = create_engine(
    f"postgresql+psycopg2://postgres:{PASSWORD}@localhost:5432/vivienda_sevilla"
)

# Área de descarga: unión de las secciones + 1 km de margen, en lat/lon para OSM
secc = gpd.read_postgis("SELECT geom FROM clean.secciones", engine, geom_col="geom")
area = gpd.GeoSeries([secc.geometry.union_all().buffer(1000)], crs=25830).to_crs(4326).iloc[0]

# Etiquetas de OSM que descargamos en cada capa
CAPAS = {
    "osm_paradas": {"highway": "bus_stop",
                    "railway": ["tram_stop", "station", "halt", "subway_entrance"]},
    "osm_servicios": {"amenity": ["hospital", "clinic", "doctors", "pharmacy",
                                  "school", "kindergarten", "college", "university"],
                      "shop": ["supermarket", "convenience", "mall"]},
    "osm_verde": {"leisure": ["park", "garden"],
                  "landuse": ["grass", "recreation_ground", "forest"]},
}

def descargar_con_reintentos(tags, intentos=5):
    """Descarga de Overpass con espera creciente si el servidor está saturado."""
    espera = 30
    for i in range(1, intentos + 1):
        try:
            return ox.features_from_polygon(area, tags)
        except Exception as e:
            print(f"Intento {i}/{intentos} fallido: {str(e)[:80]}")
            if i == intentos:
                raise
            print(f"Esperando {espera} s antes de reintentar...")
            time.sleep(espera)
            espera *= 2

for nombre, tags in CAPAS.items():
    # Si la capa ya está cargada, no se vuelve a descargar
    if inspect(engine).has_table(nombre, schema="raw"):
        print(nombre, "ya existe en la base de datos, se omite")
        continue

    gdf = descargar_con_reintentos(tags).reset_index(drop=True)

    # Columna "tipo": primer valor no nulo entre las etiquetas descargadas
    keys = [k for k in tags if k in gdf.columns]
    gdf["tipo"] = gdf[keys].bfill(axis=1).iloc[:, 0].astype(str)

    if nombre == "osm_verde":
        # Las zonas verdes se mantienen como polígonos
        gdf = gdf[gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
    else:
        # Paradas y servicios se convierten en puntos
        gdf["geometry"] = gdf.geometry.representative_point()

    gdf = gdf[["tipo", "geometry"]]
    gdf.to_postgis(nombre, engine, schema="raw", if_exists="replace", index=False)
    print(nombre, len(gdf))