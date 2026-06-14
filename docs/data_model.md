# Data Model - Modelo de Datos

Especificación completa del esquema de datos para PostgreSQL y Qdrant.

## 📋 Tabla de Contenidos

1. [Overview](#overview)
2. [PostgreSQL Schema](#postgresql-schema)
3. [Qdrant Payloads](#qdrant-payloads)
4. [Relationships](#relationships)
5. [Indices](#indices)
6. [Query Patterns](#query-patterns)

---

## Overview

El sistema utiliza dos bases de datos:

```
PostgreSQL
├─ Metadatos (video, text_segment, etc.)
├─ Índices Full-Text Search (FTS)
├─ Entidades y relaciones
└─ Tags y categorización

Qdrant (Vector DB)
├─ Embeddings (4096 dims)
├─ Frames visuales
├─ Payloads normalizados
└─ Fast similarity search
```

---

## PostgreSQL Schema

### 1. Tabla: `video`

Información general sobre los videos indexados.

```sql
CREATE TABLE video (
    video_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Identificadores
    video_nombre VARCHAR(255) NOT NULL,
    video_code VARCHAR(100),
    
    -- Metadata
    descripcion TEXT,
    duracion_segundos FLOAT,
    url VARCHAR(500),
    fecha_creacion TIMESTAMP WITH TIME ZONE,
    
    -- Tecnico
    source_type VARCHAR(50),  -- 'youtube', 'local', 'upload', etc.
    metadata JSONB DEFAULT '{}',
    
    -- Auditoría
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes
    CONSTRAINT unique_video_code UNIQUE NULLS NOT DISTINCT (video_code)
);

CREATE INDEX idx_video_nombre ON video(video_nombre);
CREATE INDEX idx_video_created_at ON video(created_at);
CREATE INDEX idx_video_metadata ON video USING GIN (metadata);
```

### 2. Tabla: `text_segment`

Fragmentos de texto transcrito o segmentado.

```sql
CREATE TABLE text_segment (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Foreign Keys
    video_id UUID NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    
    -- Contenido
    texto TEXT NOT NULL,
    language VARCHAR(10) DEFAULT 'es',
    
    -- Timestamps
    timestamp_inicio FLOAT NOT NULL,  -- segundos
    timestamp_fin FLOAT,
    duracion FLOAT GENERATED ALWAYS AS 
        (timestamp_fin - timestamp_inicio) STORED,
    
    -- Metadata
    segment_type VARCHAR(50),  -- 'subtitle', 'transcription', 'summary'
    confidence FLOAT,
    metadata JSONB DEFAULT '{}',
    
    -- Auditoría
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Ordering
    segment_order INT
);

-- Full-Text Search Index (español)
CREATE INDEX idx_text_segment_fts ON text_segment USING GIN (
    to_tsvector('spanish', texto)
);

-- Búsqueda por video
CREATE INDEX idx_text_segment_video_id ON text_segment(video_id);

-- Búsqueda por timestamp (para clips)
CREATE INDEX idx_text_segment_timestamp ON text_segment(
    video_id, timestamp_inicio, timestamp_fin
);

-- Metadata
CREATE INDEX idx_text_segment_metadata ON text_segment USING GIN (metadata);
```

### 3. Tabla: `entity`

Entidades nombradas (personas, lugares, conceptos).

```sql
CREATE TABLE entity (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Foreign Keys
    video_id UUID NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    segment_id UUID REFERENCES text_segment(id) ON DELETE SET NULL,
    
    -- Contenido
    entity_text VARCHAR(255) NOT NULL,
    entity_type VARCHAR(50),  -- 'PERSON', 'LOCATION', 'CONCEPT', 'ORGANIZATION'
    
    -- Confianza
    confidence FLOAT DEFAULT 0.5,  -- 0-1
    
    -- Origen
    source_type VARCHAR(50),  -- 'segmento', 'bloque', 'frame', 'manual'
    detection_method VARCHAR(50),  -- 'NER', 'regex', 'manual'
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    
    -- Auditoría
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Constraints
    CONSTRAINT entity_confidence_range CHECK (confidence >= 0 AND confidence <= 1)
);

-- Búsqueda por entidad
CREATE INDEX idx_entity_text ON entity(entity_text);
CREATE INDEX idx_entity_type ON entity(entity_type);
CREATE INDEX idx_entity_video_id ON entity(video_id);

-- Full-text search en entidades
CREATE INDEX idx_entity_text_fts ON entity USING GIN (
    to_tsvector('spanish', entity_text)
);
```

### 4. Tabla: `tag`

Etiquetas y categorías.

```sql
CREATE TABLE tag (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tag_name VARCHAR(100) NOT NULL UNIQUE,
    tag_category VARCHAR(50),  -- 'topic', 'skill', 'language', etc.
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_tag_name ON tag(tag_name);
CREATE INDEX idx_tag_category ON tag(tag_category);
```

### 5. Tabla: `video_tag`

Relación muchos-a-muchos entre videos y tags.

```sql
CREATE TABLE video_tag (
    video_id UUID NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    tag_id UUID NOT NULL REFERENCES tag(id) ON DELETE CASCADE,
    confidence FLOAT DEFAULT 1.0,
    added_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (video_id, tag_id)
);

CREATE INDEX idx_video_tag_tag_id ON video_tag(tag_id);
CREATE INDEX idx_video_tag_video_id ON video_tag(video_id);
```

### 6. Tabla: `file_registry`

Registro de archivos ingestionados (para evitar re-procesamiento).

```sql
CREATE TABLE file_registry (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    file_path VARCHAR(500) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_hash VARCHAR(64) NOT NULL UNIQUE,  -- SHA-256
    
    video_id UUID REFERENCES video(video_id) ON DELETE SET NULL,
    
    status VARCHAR(50),  -- 'pending', 'success', 'error', 'processing'
    error_message TEXT,
    
    processing_time_ms INT,
    row_count INT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_file_registry_status ON file_registry(status);
CREATE INDEX idx_file_registry_video_id ON file_registry(video_id);
CREATE INDEX idx_file_registry_hash ON file_registry(file_hash);
```

### 7. Vista: `video_search_combined`

Vista útil para búsquedas combinadas.

```sql
CREATE VIEW video_search_combined AS
SELECT
    ts.id as doc_id,
    ts.video_id,
    v.video_nombre,
    'text_segment' as doc_type,
    ts.texto as content,
    ts.timestamp_inicio,
    ts.timestamp_fin,
    ts.language,
    'text' as content_type,
    ts.created_at
FROM text_segment ts
JOIN video v ON ts.video_id = v.video_id

UNION ALL

SELECT
    e.id as doc_id,
    e.video_id,
    v.video_nombre,
    'entity' as doc_type,
    e.entity_text as content,
    NULL as timestamp_inicio,
    NULL as timestamp_fin,
    'es' as language,
    'entity' as content_type,
    e.created_at
FROM entity e
JOIN video v ON e.video_id = v.video_id;
```

---

## Qdrant Payloads

Estructura de datos almacenados en Qdrant para cada punto (vector).

### Collection: `video_search_hybrid`

```python
# Configuración de colección
{
    "name": "video_search_hybrid",
    "vectors": {
        "size": 4096,           # Dimensión del embedding
        "distance": "Cosine"    # Métrica de distancia
    },
    "payload_schema": {
        "video_id": {
            "type": "keyword"
        },
        "doc_type": {
            "type": "keyword"
        },
        "source_pk": {
            "type": "keyword"
        },
        "text": {
            "type": "text"
        },
        "timestamp": {
            "type": "float"
        },
        "tags": {
            "type": "array"
        },
        "metadata": {
            "type": "object"
        }
    }
}
```

### Estructura de Payload

```python
{
    # Identificadores
    "video_id": "550e8400-e29b-41d4-a716-446655440000",
    "doc_type": "text_segment",  # text_segment, visual_frame, entity
    "source_pk": "650e8400-e29b-41d4-a716-446655440001",
    
    # Contenido
    "text": "En esta lección cubrimos los fundamentos de machine learning...",
    "language": "es",
    
    # Timestamps (para clips)
    "timestamp": 45.5,  # inicio en segundos
    "duration": 74.8,   # duración en segundos
    
    # Categorización
    "tags": ["machine-learning", "tutorial", "basico"],
    "video_nombre": "Machine Learning 101",
    
    # Metadata adicional
    "metadata": {
        "source_type": "transcription",
        "confidence": 0.95,
        "segment_order": 3
    }
}
```

### Ejemplos por doc_type

#### text_segment
```python
{
    "video_id": "550e8400-e29b-41d4-a716-446655440000",
    "doc_type": "text_segment",
    "source_pk": "650e8400-e29b-41d4-a716-446655440001",
    "text": "Definición: Machine learning es...",
    "timestamp": 45.5,
    "duration": 20.0,
    "language": "es",
    "tags": ["ML", "definition"],
    "video_nombre": "ML 101",
    "metadata": {
        "segment_type": "transcription",
        "confidence": 0.98,
        "segment_order": 1
    }
}
```

#### visual_frame
```python
{
    "video_id": "550e8400-e29b-41d4-a716-446655440000",
    "doc_type": "visual_frame",
    "source_pk": "750e8400-e29b-41d4-a716-446655440002",
    "text": "Descripción de frame: diagrama de red neuronal",
    "timestamp": 125.3,
    "duration": 0.033,  # 30fps ≈ 33ms
    "language": "es",
    "tags": ["neural-network", "diagram"],
    "video_nombre": "ML 101",
    "metadata": {
        "frame_type": "diagram",
        "frame_number": 3759,
        "ocr_text": "Neural Network Layers"
    }
}
```

#### entity
```python
{
    "video_id": "550e8400-e29b-41d4-a716-446655440000",
    "doc_type": "entity",
    "source_pk": "850e8400-e29b-41d4-a716-446655440003",
    "text": "Andrew Ng",
    "timestamp": null,
    "language": "es",
    "tags": ["person", "researcher"],
    "video_nombre": "ML 101",
    "metadata": {
        "entity_type": "PERSON",
        "confidence": 0.95,
        "source_type": "NER"
    }
}
```

---

## Relationships

### Entity-Relationship Diagram

```
┌──────────────┐
│    video     │
├──────────────┤
│ video_id (PK)│◄──────┐
│ video_nombre │       │
│ duracion_..  │       │
└──────────────┘       │
       ◄────────┐       │
       │        │       │
       │   1    │       │  1
       │    ┌───┴───────┴──────┐
       │    │                  │
       M    M              M    M
       │    │                  │
┌──────┴──────────┐    ┌────────┴──────────┐
│  text_segment   │    │      entity       │
├─────────────────┤    ├──────────────────┤
│ id (PK)         │    │ id (PK)          │
│ video_id (FK)   │    │ video_id (FK)    │
│ texto           │    │ segment_id (FK)  │
│ timestamp_..    │    │ entity_text      │
└─────────────────┘    │ entity_type      │
                       └──────────────────┘
       ◄──────────────────────►
       (1 segmento puede
        contener N entidades)
        
┌──────────────┐
│     tag      │
├──────────────┤
│ id (PK)      │
│ tag_name     │
└──────────────┘
       ▲
       │  N
       │  video_tag (relation table)
       │  M
       │
┌──────┴──────┐
│    video    │
└─────────────┘
```

---

## Indices

### PostgreSQL Indices

#### Critical Indices (Performance)
```sql
-- Full-Text Search
CREATE INDEX idx_text_segment_fts ON text_segment 
    USING GIN (to_tsvector('spanish', texto));

-- Entity Search
CREATE INDEX idx_entity_text_fts ON entity 
    USING GIN (to_tsvector('spanish', entity_text));

-- Video lookup
CREATE INDEX idx_text_segment_video_id ON text_segment(video_id);

-- Timestamp range queries
CREATE INDEX idx_text_segment_timestamp ON text_segment(
    video_id, timestamp_inicio, timestamp_fin
);
```

#### JSONB Indices
```sql
-- Metadata search
CREATE INDEX idx_video_metadata ON video USING GIN (metadata);
CREATE INDEX idx_entity_metadata ON entity USING GIN (metadata);
```

#### Other Useful Indices
```sql
-- Tag lookups
CREATE INDEX idx_tag_name ON tag(tag_name);
CREATE INDEX idx_video_tag_tag_id ON video_tag(tag_id);

-- File registry
CREATE INDEX idx_file_registry_status ON file_registry(status);
CREATE INDEX idx_file_registry_hash ON file_registry(file_hash);

-- Audit timestamps
CREATE INDEX idx_video_created_at ON video(created_at);
CREATE INDEX idx_text_segment_created_at ON text_segment(created_at);
```

### Qdrant Indices

Qdrant maneja automáticamente índices vectoriales (HNSW).

```python
# No requiere configuración manual, pero se puede personalizar:
{
    "hnsw_config": {
        "m": 16,                    # Número de conexiones
        "ef_construct": 200,        # Construcción EF
        "ef": 256,                  # EF para búsqueda
        "max_indexing_threads": 4
    },
    "payload_indexing": [
        {
            "field_name": "video_id",
            "field_schema": "keyword"
        },
        {
            "field_name": "doc_type",
            "field_schema": "keyword"
        },
        {
            "field_name": "timestamp",
            "field_schema": "float"
        }
    ]
}
```

---

## Query Patterns

### 1. Búsqueda por Keyword

```sql
-- PostgreSQL FTS
SELECT *
FROM text_segment
WHERE to_tsvector('spanish', texto) @@ 
      plainto_tsquery('spanish', 'machine learning')
ORDER BY ts_rank(to_tsvector('spanish', texto), 
                 plainto_tsquery('spanish', 'machine learning')) DESC
LIMIT 50;
```

### 2. Búsqueda por Timestamp

```sql
-- Buscar segmentos en rango de tiempo
SELECT *
FROM text_segment
WHERE video_id = $1
  AND timestamp_inicio >= $2
  AND timestamp_fin <= $3
ORDER BY timestamp_inicio ASC;
```

### 3. Búsqueda de Entidades por Video

```sql
-- Entidades en un video
SELECT DISTINCT entity_text, entity_type
FROM entity
WHERE video_id = $1
ORDER BY confidence DESC;
```

### 4. Videos con Tag

```sql
-- Obtener videos con una etiqueta
SELECT DISTINCT v.*
FROM video v
JOIN video_tag vt ON v.video_id = vt.video_id
JOIN tag t ON vt.tag_id = t.id
WHERE t.tag_name = $1;
```

### 5. Búsqueda Combinada (VIEW)

```sql
-- Buscar en texto + entidades + tags
SELECT *
FROM video_search_combined
WHERE to_tsvector('spanish', content) @@ 
      plainto_tsquery('spanish', $1)
  AND video_id IN (
    SELECT vt.video_id
    FROM video_tag vt
    JOIN tag t ON vt.tag_id = t.id
    WHERE t.tag_name = ANY($2)
  )
LIMIT 50;
```

### 6. Búsqueda Vectorial (Qdrant)

```python
# Búsqueda por embedding
results = qdrant_client.search(
    collection_name="video_search_hybrid",
    query_vector=query_embedding,  # [4096 floats]
    query_filter=models.Filter(
        must=[
            models.FieldCondition(
                key="doc_type",
                match=models.MatchValue(value="text_segment")
            )
        ]
    ),
    limit=50,
    score_threshold=0.5
)
```

---

## Estadísticas Esperadas

```sql
-- Tamaño típico
-- 1000 videos × 100 segmentos cada uno = 100,000 text_segments
-- ~500KB por segmento en promedio = 50GB en PostgreSQL

-- Queries típicos
SELECT COUNT(*) FROM video;                   -- ~1000
SELECT COUNT(*) FROM text_segment;            -- ~100,000
SELECT COUNT(*) FROM entity;                  -- ~50,000

-- Performance típico (con índices)
FTS Query:       50-200ms
Entity Query:    10-50ms
Vector Query:    100-500ms (Qdrant)
RRF Fusion:      50-100ms
```

---

**Última actualización:** Junio 2026
