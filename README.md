
# ETL Spotify con Docker

Pipeline ETL en Python que extrae datos de Spotify, los carga en PostgreSQL y los transforma en un modelo analítico por capas: `raw`, `staging` y `mart`.

## Arquitectura de Contenedores

```mermaid
flowchart LR
    U[Usuario / Docker Compose] --> DB[(Contenedor db\nImagen: postgres:16)]
    U --> ETL[(Contenedor etl\nImagen base: python:3.12)]

    ETL -->|depends_on + healthcheck| DB
    ETL -->|python -m etl.main| APP[Aplicación ETL]
    ETL -->|volumen ./logs:/app/logs| LOGS[Logs locales]

    subgraph ETL_C [Contenedor etl]
      APP --> REQ[Dependencias:\nrequests\npsycopg2-binary\npython-dotenv\npandas]
      APP --> CODE[Código Python:\nextract / load / transform]
      APP --> ENV[Variables .env]
    end

    subgraph DB_C [Contenedor db]
      DB --> SCH[Esquemas:\nraw / staging / mart]
      DB --> HC[Healthcheck:\npg_isready]
    end
```

## Flujo ETL y Modelo de Datos

```mermaid
flowchart TD
    A[Spotify API] -->|Search playlists / tracks / artists| B[Extract Layer - Python]
    B -->|Insert JSON + ingestion_time| C[(raw schema)]
    C -->|Latest per business key| D[(staging schema)]
    D -->|Upsert dimensions| E[(mart dimensions)]
    D -->|Load facts| F[(mart fact table)]

    subgraph RAW [Raw - Historical Append]
      C1[raw.playlists]
      C2[raw.tracks]
      C3[raw.artists]
    end

    subgraph STG [Staging - Latest Snapshot]
      D1[staging.playlists]
      D2[staging.tracks]
      D3[staging.artists]
    end

    subgraph MART [Mart - Analytics Model]
      E1[dim_playlists]
      E2[dim_artists]
      E3[dim_tracks]
      F1[fact_playlist_tracks]
    end

    C --- C1
    C --- C2
    C --- C3
    D --- D1
    D --- D2
    D --- D3
    E --- E1
    E --- E2
    E --- E3
    F --- F1
```

## Idempotencia y Manejo Temporal

El esquema `raw` conserva histórico con `ingestion_time`, permitiendo múltiples versiones del mismo registro a lo largo del tiempo. Luego, en `staging` se materializa el estado más reciente por clave de negocio tomando la última ingesta disponible. Finalmente, `mart` mantiene un estado analítico estable mediante estrategias de actualización controlada, por lo que re-ejecutar el ETL no rompe consistencia.

## Modelo Estrella (MART)

```mermaid
flowchart LR
    F[(fact_playlist_tracks)]
    DP[(dim_playlists)]
    DT[(dim_tracks)]
    DA[(dim_artists)]

    F -->|playlist_id| DP
    F -->|track_id| DT
    F -->|artist_id| DA
    DT -->|artist_id| DA
```

La tabla de hechos concentra la relación playlist-track-artista y las dimensiones aportan contexto descriptivo para análisis.

## Arquitectura de Carpetas

```text
ETL-Docker/
├── Docker/                  # Imagen y configuración del contenedor ETL
├── db/                      # Inicialización de base de datos y capa RAW
├── etl/
│   ├── extract/             # Extracción desde Spotify API
│   ├── load/                # Carga de datos crudos en RAW
│   ├── transform/           # Transformaciones a STAGING y MART
│   ├── utils/               # Utilidades compartidas (logger)
│   └── main.py              # Orquestación del pipeline completo
├── docker-compose.yml       # Orquestación de contenedores (db + etl)
├── requirements.txt         # Dependencias Python
├── .env.example             # Variables de entorno de ejemplo
└── README.md
```

## Scripts Python (Resumen Breve)

- `etl/extract/spotify_client.py`: gestiona autenticación y requests a Spotify (playlists, tracks y artistas) con paginación y manejo básico de errores.
- `etl/load/load_artists_raw.py`: inserta artistas en `raw.artists` en formato JSON, con control de conflictos.
- `etl/transform/playlist_transform.py`: crea `staging` y transforma datos desde `raw` hacia un estado curado.
- `etl/transform/mart_transform.py`: crea y carga el modelo analítico de `mart` (dimensiones + hechos).
- `etl/main.py`: orquesta el flujo completo ETL desde extracción hasta carga final en `mart`.
- `db/init_db.py`: inicializa esquemas y tablas base de `raw` para preparar la base de datos.

## Herramienta Opcional de Consulta

De forma opcional, durante el desarrollo se puede usar un cliente SQL para inspeccionar resultados. En este proyecto se utilizó DBeaver conectando al contenedor de PostgreSQL para validar tablas y datos.

## Uso

1. Crear `.env` desde `.env.example` y completar credenciales.
2. Ejecutar `docker compose up --build`.
3. Revisar logs en consola o en `logs/etl.log`.
