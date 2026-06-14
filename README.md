# Consultas OpenWebUI - Sistema de Búsqueda Híbrida y RAG para Videos

Sistema avanzado de búsqueda y generación aumentada por recuperación (RAG) especializado en indexación y consultas sobre contenido de videos. Combina búsqueda textual, semántica y visual mediante un pipeline híbrido inteligente.

## 📋 Tabla de Contenidos

- [Características](#características)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Uso](#uso)
- [Arquitectura](#arquitectura)
- [API Endpoints](#api-endpoints)
- [Desarrollo](#desarrollo)
- [Troubleshooting](#troubleshooting)

## ✨ Características

### Búsqueda Híbrida Multimodal
- **Búsqueda Lexical**: Búsqueda de palabras clave en texto indexado
- **Búsqueda Semántica**: Búsqueda vectorial usando embeddings (4096 dimensiones)
- **Búsqueda de Entidades**: Búsqueda de nombres, conceptos y entidades nombradas
- **Búsqueda Visual**: Búsqueda en frames y contenido visual de videos
- **Búsqueda por Tags**: Búsqueda por metadatos y etiquetas

### Fusion Inteligente de Resultados
- **RRF (Reciprocal Rank Fusion)**: Fusiona resultados de múltiples fuentes
- **Normalización de Scores**: Combina scores de diferentes estrategias
- **Deduplicación**: Elimina resultados duplicados automáticamente
- **Scoring de Confianza**: Calcula confianza según fuentes que recuperaron el resultado

### Generación de Respuestas
- **Answer Builder**: Construye respuestas textuales desde candidatos recuperados
- **Respuestas Compactas**: Formato optimizado para OpenWebUI
- **Modo Debug**: Respuestas detalladas para depuración

### Ingesta Flexible
- Soporta JSONs textuales y visuales
- Normalización automática de datos
- Indexación bidireccional (PostgreSQL + Qdrant)
- Tracking de archivos ingestionados

## 🔧 Requisitos

### Sistema
- Docker y Docker Compose
- Python 3.11+
- 2GB RAM mínimo (4GB recomendado)

### Dependencias Externas
- PostgreSQL 16
- Qdrant (vector database)
- OpenRouter API key (para embeddings)

## 📦 Instalación

### 1. Clonar el Repositorio
```bash
git clone <repository-url>
cd Consultas_OpenwebUI-main
```

### 2. Crear Archivo de Configuración
```bash
cp .env.example .env
```

Edita `.env` con tus valores:
```env
# OpenRouter API
OPENROUTER_API_KEY=tu_api_key_aqui

# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=video_search
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# Qdrant
QDRANT_URL=http://qdrant:6333
QDRANT_API_KEY=

# App
APP_ENV=dev
LOG_LEVEL=INFO
```

### 3. Iniciar Servicios con Docker Compose
```bash
docker-compose up -d
```

Espera 10-15 segundos para que PostgreSQL esté listo.

### 4. Crear Base de Datos e Índices
```bash
# Desde dentro del contenedor API o localmente:
python scripts/run_migrations.py
python scripts/create_qdrant_collection.py
python scripts/create_qdrant_payload_indexes.py
```

### 5. Verificar Instalación
```bash
python scripts/smoke_test_connections.py
python scripts/smoke_test_qdrant_status.py
python scripts/smoke_test_db_counts.py
```

## ⚙️ Configuración

### Variables de Entorno Principales

| Variable | Descripción | Default |
|----------|-------------|---------|
| `OPENROUTER_API_KEY` | API key para embeddings OpenRouter | - |
| `QDRANT_URL` | URL de Qdrant | http://localhost:6333 |
| `QDRANT_COLLECTION` | Nombre de colección Qdrant | video_search_hybrid |
| `QDRANT_VECTOR_SIZE` | Dimensión de embeddings | 4096 |
| `embedding_model` | Modelo de embedding | qwen/qwen3-embedding-8b |
| `default_top_k` | Resultados por defecto | 10 |
| `reranker_enabled` | Activar reranking | false |

Ver `app/core/config.py` para la lista completa.

### Configuración de Búsqueda

```python
# En app/core/config.py
default_top_k = 10        # Resultados devueltos
lexical_top_k = 50        # Candidatos lexical
vector_top_k = 50         # Candidatos semántica
entity_top_k = 30         # Candidatos entidades
visual_top_k = 50         # Candidatos visuales
rrf_k = 60                # Parámetro K para RRF
```

## 🚀 Uso

### Iniciar la API
```bash
# Con Docker
docker-compose up api

# O localmente
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

La API estará disponible en `http://localhost:8000`

### Health Check
```bash
curl http://localhost:8000/health
```

**Respuesta:**
```json
{
  "status": "ok",
  "app": "video-search-rag",
  "env": "dev"
}
```

### Ingesta de Datos

#### Formato JSON Textual
```json
{
  "id": "video_123",
  "video_nombre": "Mi Video",
  "segments": [
    {
      "id": "seg_1",
      "texto": "Contenido del segmento",
      "timestamp_inicio": 0.0,
      "timestamp_fin": 10.5
    }
  ],
  "tags": ["educativo", "tutorial"]
}
```

#### Ingesta
```bash
python scripts/ingest_all.py
```

### Búsqueda

#### Request
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "¿En qué videos se menciona Python?",
    "limit": 5,
    "debug": false
  }'
```

#### Response (Modo Compacto)
```json
{
  "status": "success",
  "query": "¿En qué videos se menciona Python?",
  "answer": "Python se menciona en los siguientes videos...",
  "evidence": [
    {
      "video_id": "video_123",
      "video_nombre": "Tutorial Python Avanzado",
      "relevancia": "alta",
      "segmento": "En esta lección cubrimos..."
    }
  ],
  "query_type": "text"
}
```

#### Response (Modo Debug)
```json
{
  "status": "success",
  "query": "¿En qué videos se menciona Python?",
  "query_type": "text",
  "candidates": [
    {
      "video_id": "video_123",
      "doc_type": "text_segment",
      "text": "...",
      "sources": ["lexical", "semantic"],
      "confidence": "alta",
      "rrf_score": 0.85
    }
  ],
  "answer": "...",
  "execution_time_ms": 145
}
```

### Tipos de Consultas Detectadas Automáticamente

| Patrón | Tipo | Búsquedas Ejecutadas |
|--------|------|---------------------|
| "¿cuántos videos...?" | COUNT | Entity, Lexical, Visual |
| "aparece", "se ve" | VISUAL | Visual, Semantic |
| "menciona", "dice", "texto" | TEXT | Lexical, Semantic, Entity |
| Consulta genérica | GENERAL | Todas (hybrid) |

## 🏗️ Arquitectura

### Flujo General

```
USER QUERY
    ↓
[Query Router] → Detecta tipo de consulta
    ↓
[Parallel Search] → Ejecuta múltiples estrategias:
    ├─ Entity Search (PostgreSQL)
    ├─ Lexical Search (PostgreSQL FTS)
    ├─ Semantic Search (Qdrant)
    ├─ Visual Search (Qdrant)
    └─ Tag Search (PostgreSQL)
    ↓
[Result Fusion] → RRF + Normalización + Deduplicación
    ↓
[Reranking] (opcional) → Reordena por relevancia
    ↓
[Answer Builder] → Construye respuesta textual
    ↓
[Format Response] → Respuesta compacta o debug
    ↓
RESPONSE TO USER
```

### Componentes

#### `app/routing/` - Query Router
Analiza la consulta y determina:
- Tipo de consulta (COUNT, VISUAL, TEXT, GENERAL)
- Parámetros especiales
- Qué búsquedas ejecutar

#### `app/retrieval/` - Estrategias de Búsqueda
- `entity_search.py` - Búsqueda de entidades
- `lexical_search.py` - Búsqueda por palabras clave
- `semantic_search.py` - Búsqueda vectorial
- `visual_search.py` - Búsqueda visual
- `tag_search.py` - Búsqueda por tags
- `hybrid_search.py` - Orquestación híbrida

#### `app/fusion/` - Fusión de Resultados
- Reciprocal Rank Fusion (RRF)
- Normalización de scores
- Deduplicación inteligente

#### `app/answering/` - Generación de Respuestas
- `answer_builder.py` - Construcción de respuestas textuales
- `compact_response.py` - Formato compacto para OpenWebUI
- `confidence.py` - Cálculo de confianza

#### `app/db/` - Persistencia
- `postgres.py` - Conexión y operaciones PostgreSQL
- `qdrant.py` - Conexión y operaciones Qdrant

#### `app/embeddings/` - Generación de Embeddings
- `openrouter_embeddings.py` - Embeddings vía OpenRouter
- `batch_embeddings.py` - Procesamiento batch

### Base de Datos

#### PostgreSQL - Tablas Principales
```sql
-- Videos
CREATE TABLE video (
  video_id UUID PRIMARY KEY,
  video_nombre VARCHAR,
  metadata JSONB
);

-- Segmentos textuales
CREATE TABLE text_segment (
  id UUID PRIMARY KEY,
  video_id UUID REFERENCES video,
  texto TEXT,
  timestamp_inicio FLOAT,
  timestamp_fin FLOAT
);

-- Entidades (nombres, conceptos)
CREATE TABLE entity (
  id UUID PRIMARY KEY,
  video_id UUID REFERENCES video,
  entity_text VARCHAR,
  entity_type VARCHAR,
  source_type VARCHAR -- 'segmento', 'bloque', 'frame'
);

-- Índices Full-Text Search
CREATE INDEX idx_text_segment_fts ON text_segment USING GIN (to_tsvector('spanish', texto));
```

#### Qdrant - Estructura de Payloads
```python
{
  "video_id": "uuid",
  "doc_type": "text_segment|visual_frame|block_entity",
  "source_pk": "uuid",
  "text": "contenido indexado",
  "timestamp": 123.45,
  "tags": ["tag1", "tag2"],
  "metadata": {}
}
```

## 📡 API Endpoints

### Search
```
POST /search
```

**Request:**
```json
{
  "query": "string (required)",
  "limit": "integer (1-50, default=5)",
  "debug": "boolean (default=true)",
  "max_evidence_items": "integer (1-20, default=5)"
}
```

**Response:** `SearchResponse` o `CompactSearchResponse`

### Answer (Directa)
```
POST /answer
```

**Request:**
```json
{
  "query": "string",
  "candidates": [...]
}
```

**Response:** `AnswerResponse`

### Health
```
GET /health
```

**Response:**
```json
{
  "status": "ok",
  "app": "video-search-rag",
  "env": "dev"
}
```

### Ingest (Datos)
```
POST /ingest
```

**Formatos soportados:**
- JSON textual (texto + timestamps)
- JSON visual (frames + coordenadas)

### Evaluate (Evaluación)
```
GET /evaluate/metrics
```

Métricas de performance del sistema.

## 👨‍💻 Desarrollo

### Setup Local

```bash
# 1. Crear virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Instalar para desarrollo
pip install -e .

# 4. Iniciar servicios
docker-compose up -d postgres qdrant

# 5. Ejecutar app
uvicorn app.main:app --reload
```

### Estructura de Directorios

```
Consultas_OpenwebUI-main/
├── app/
│   ├── main.py                 # FastAPI app
│   ├── api/                    # Rutas API
│   ├── routing/                # Query router
│   ├── retrieval/              # Estrategias búsqueda
│   ├── fusion/                 # Fusión resultados
│   ├── answering/              # Generación respuestas
│   ├── embeddings/             # Embeddings
│   ├── indexing/               # Indexación
│   ├── ingestion/              # Ingesta de datos
│   ├── normalization/          # Limpieza datos
│   ├── db/                     # Conexiones BD
│   ├── schemas/                # Pydantic models
│   ├── core/
│   │   ├── config.py           # Configuración
│   │   ├── constants.py        # Constantes
│   │   ├── logging.py          # Logging
│   │   └── exceptions.py       # Excepciones
│   └── utils/                  # Utilidades
├── scripts/                    # Scripts de setup
├── sql/
│   ├── migrations/             # Migraciones BD
│   └── seeds/                  # Datos iniciales
├── tests/                      # Tests
├── docs/                       # Documentación
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

### Scripts Útiles

```bash
# Migraciones
python scripts/run_migrations.py

# Setup Qdrant
python scripts/create_qdrant_collection.py
python scripts/create_qdrant_payload_indexes.py

# Ingesta
python scripts/ingest_all.py

# Smoke tests
python scripts/smoke_test_connections.py
python scripts/smoke_test_qdrant_status.py
python scripts/smoke_test_hybrid_search.py
python scripts/smoke_test_query_router.py

# Reconstruir índices
python scripts/rebuild_qdrant_index.py
python scripts/rebuild_entity_index.py
```

### Testing

```bash
# Tests unitarios
pytest tests/unit/ -v

# Tests integración
pytest tests/integration/ -v

# Tests e2e
pytest tests/e2e/ -v

# Cobertura
pytest --cov=app tests/
```

### Agregar Nuevas Búsquedas

1. Crear archivo en `app/retrieval/new_search.py`:
```python
def custom_search(query: str, top_k: int) -> list[dict]:
    # Tu lógica
    return results
```

2. Integrar en `app/retrieval/hybrid_search.py`
3. Registrar en `app/routing/query_router.py`

### Agregar Nuevo Embedder

1. Crear proveedor en `app/embeddings/providers/`
2. Heredar de `BaseEmbeddingProvider`
3. Actualizar `app/embeddings/client.py`
4. Configurar en `.env`

## 🐛 Troubleshooting

### Error: "connection refused" a PostgreSQL
```bash
# Verificar estado
docker-compose ps

# Reiniciar servicio
docker-compose restart postgres

# Esperar 10 segundos y reintentar
```

### Error: "Qdrant collection not found"
```bash
# Crear colección
python scripts/create_qdrant_collection.py
python scripts/create_qdrant_payload_indexes.py
```

### Error: "OPENROUTER_API_KEY not set"
```bash
# Verificar .env contiene la key
cat .env | grep OPENROUTER_API_KEY

# O establecer variable de entorno
export OPENROUTER_API_KEY=your_key_here
```

### Respuestas lenta
1. Verificar índices: `python scripts/smoke_test_qdrant_index.py`
2. Aumentar `top_k` en config puede mejorar recall
3. Habilitar reranking (más lento pero mejor orden)

### Memory leak
```bash
# Reiniciar servicios
docker-compose restart api

# Ver logs
docker-compose logs api -f
```

## 📚 Documentación Adicional

- [Arquitectura Detallada](docs/architecture.md)
- [Flujo de Búsqueda](docs/search_flow.md)
- [Modelo de Datos](docs/data_model.md)
- [Payloads Qdrant](docs/qdrant_payloads.md)
- [Endpoints PostgREST](docs/postgrest_endpoints.md)
- [Plan de Evaluación](docs/evaluation_plan.md)

## 📊 Performance

### Benchmarks (Típicos)
- Búsqueda Simple: 50-150ms
- Búsqueda Híbrida: 200-500ms
- Generación de Respuesta: 100-300ms
- **Total**: 350-950ms

### Escalabilidad
- Soporta hasta 10K videos en una instancia
- Para 100K+ videos, considerar sharding en PostgreSQL
- Qdrant escalable horizontalmente

## 🤝 Contribuir

1. Fork el proyecto
2. Crear rama feature (`git checkout -b feature/AmazingFeature`)
3. Commit cambios (`git commit -m 'Add AmazingFeature'`)
4. Push a rama (`git push origin feature/AmazingFeature`)
5. Abrir Pull Request

## 📝 Licencia

[Especificar licencia]

## 📞 Soporte

Para preguntas o issues:
1. Revisar [Troubleshooting](#troubleshooting)
2. Consultar [docs/](docs/)
3. Abrir issue en repositorio

---

**Última actualización:** Junio 2026
**Versión:** 0.1.0
