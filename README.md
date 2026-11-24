# Spotify Listening Lakehouse

Pipeline de datos de extremo a extremo que convierte mi historial de escucha de Spotify en un lakehouse en **Databricks Free Edition** y lo muestra en un dashboard público. Coste cero, todo como código y construido sobre los temas del examen **DP-750** (Azure Databricks Data Engineer Associate).

**[Ver el dashboard](https://istoo11.github.io/Proyecto_DP-750/)**

![Dashboard](docs/preview.png)
![Información Extra](docs/preview1.png)

## Stack

- **Plataforma:** Databricks Free Edition (serverless), Unity Catalog, Lakeflow Spark Declarative Pipelines
- **Lenguajes:** Python y PySpark
- **Despliegue:** Databricks Asset Bundles
- **Fuente:** API web oficial de Spotify (OAuth2 con refresh token y PKCE)
- **Visualización:** página estática con Chart.js en GitHub Pages

## Arquitectura

```mermaid
flowchart LR
    A[API web de Spotify] -->|extract_to_volume.py| B[(Volume de UC<br/>landing/raw_events)]
    B -->|Auto Loader| C[Bronze<br/>crudo + metadatos de ingesta]
    C -->|explode, expectations,<br/>auto CDC| D[Silver<br/>plays, dim_track,<br/>dim_artist, dim_playlist SCD2]
    D -->|Materialized Views| E[Gold<br/>por hora, repetición vs descubrimiento,<br/>minutos por artista]
    E -->|export_gold_summary.py| F[gold_summary.json]
    F --> G[Dashboard en GitHub Pages]
```

1. Un script en Python extrae los datos de la API y sube el JSON crudo a un Volume de Unity Catalog.
2. Un pipeline Medallion los procesa de forma incremental.
3. Un último paso exporta un resumen de Gold a JSON, y una página estática lo convierte en gráficos.

## Qué demuestra

| Tema del DP-750 | Dónde |
|---|---|
| Databricks Asset Bundles | `databricks.yml`, `resources/` |
| Unity Catalog (catálogo, schemas, Volumes) | Landing zone y las tres capas |
| Auto Loader y gestión del esquema (`_rescued_data`) | `src/pipelines/bronze/bronze_spotify.py` |
| Expectations de calidad de datos | `src/pipelines/silver/silver_plays.py` |
| CDC, deduplicación y SCD Type 1 / Type 2 | `silver_plays.py`, `silver_playlists.py` |
| Liquid Clustering y Deletion Vectors | Definición de tablas en Silver |
| Materialized Views | `src/pipelines/gold/gold_metrics.py` |

## Modelo de datos

| Capa | Tabla | Notas |
|---|---|---|
| Bronze | `recently_played`, `top_tracks`, `top_artists`, `playlists` | Una fila por fichero aterrizado, metadatos de ingesta y `_rescued_data` |
| Silver | `plays` | Fact. Una fila por `played_at + track_id`, deduplicada con `create_auto_cdc_flow` |
| Silver | `dim_track`, `dim_artist` | Dimensiones con los últimos atributos observados |
| Silver | `dim_playlist` | **SCD Type 2**: nueva versión cuando cambian el nombre, la descripción o la visibilidad |
| Gold | `listening_by_hour` | Reproducciones y minutos por hora local, franja del día y laborable/fin de semana |
| Gold | `repeat_vs_discovery` | Proporción diaria de pistas nuevas frente a repetidas |
| Gold | `minutes_by_artist` | Ranking de artistas por minutos escuchados |

## Decisiones de diseño y retos

- **Solo hay 50 reproducciones disponibles.** El endpoint `recently-played` no tiene histórico más profundo. La extracción es incremental con el cursor `after`, que calculo a partir del `played_at` más reciente recibido en lugar de fiarme del cursor de la respuesta. Si se escuchan más de 50 pistas entre dos extracciones se pierde información, así que la extracción debe ejecutarse con frecuencia.
- **Minutos escuchados = duración de la pista.** La API no indica cuánto se escuchó de cada una, así que una pista saltada cuenta entera.
- **Descubrimiento = primera aparición en mi histórico.** El histórico arranca cuando empieza la extracción, por lo que los primeros días sobreestiman el descubrimiento y la tasa se estabiliza con el tiempo.
- **Un artista por reproducción.** Solo se usa el primer artista de cada pista, para que los minutos por artista nunca cuenten una reproducción dos veces.
- **El SCD Type 2 solo vigila atributos descriptivos.** `snapshot_id` cambia cada vez que se añade una pista a una playlist, así que se excluye para no generar una versión por cada cambio de contenido.
- **Hora local.** Spotify devuelve UTC y Gold convierte a `Europe/Madrid` mediante un parámetro del pipeline.
- **Solo endpoints vigentes en Development Mode:** `recently-played`, `top/tracks`, `top/artists` y `playlists`. Sin `audio-features`, `recommendations`, `related-artists` ni endpoints por lotes.

## Estructura del repositorio

```
.
├── databricks.yml
├── resources/
│   └── pipeline_medallion.yml
├── scripts/
│   └── get_refresh_token.py   # flujo OAuth2 con PKCE, se ejecuta una vez en local
├── src/
│   ├── ingestion/             # config, auth, cliente de la API, storage, extracción
│   ├── pipelines/
│   │   ├── bronze/
│   │   ├── silver/
│   │   └── gold/
│   └── export/                # exportación y descarga de gold_summary.json
└── docs/                      # dashboard estático para GitHub Pages
```

## Próximos pasos

- [ ] Lakeflow Job que encadene extracción, pipeline y exportación con una programación
- [ ] GitHub Actions con tests unitarios (`pytest` y PySpark local) y `bundle validate`
- [ ] `DEMO_MODE` con JSON de ejemplo para ejecutar el pipeline sin credenciales de Spotify
- [ ] Gobernanza en Unity Catalog: tags, comentarios de columna y un row filter o column mask

## Privacidad

El dashboard muestra hábitos de escucha reales (artistas y horas del día). Las credenciales viven en un `.env` fuera del repositorio.
