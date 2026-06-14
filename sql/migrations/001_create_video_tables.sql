CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;

CREATE TABLE IF NOT EXISTS video (
    video_id TEXT PRIMARY KEY,
    video_nombre TEXT NOT NULL,
    video_url TEXT,
    categoria TEXT,
    origen TEXT,
    programa TEXT,
    fecha_emision DATE,
    created_at TIMESTAMP DEFAULT now(),
    updated_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS bloque (
    bloque_id BIGSERIAL PRIMARY KEY,
    video_id TEXT NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    bloque_titulo TEXT NOT NULL,
    inicio_segundo NUMERIC,
    fin_segundo NUMERIC,
    tags JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS segmento_textual (
    segmento_id BIGSERIAL PRIMARY KEY,
    video_id TEXT NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    bloque_id BIGINT REFERENCES bloque(bloque_id) ON DELETE CASCADE,
    segmento_original_id INT,
    inicio_segundo NUMERIC NOT NULL,
    fin_segundo NUMERIC NOT NULL,
    contexto TEXT NOT NULL,
    contexto_normalizado TEXT,
    tsv tsvector GENERATED ALWAYS AS (
        to_tsvector('spanish', coalesce(contexto, ''))
    ) STORED,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS frame_visual (
    frame_pk BIGSERIAL PRIMARY KEY,
    video_id TEXT NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    frame_id TEXT NOT NULL,
    frame_segundo NUMERIC,
    description TEXT NOT NULL,
    description_normalizada TEXT,
    tags JSONB DEFAULT '[]'::jsonb,
    tsv tsvector GENERATED ALWAYS AS (
        to_tsvector('spanish', coalesce(description, ''))
    ) STORED,
    created_at TIMESTAMP DEFAULT now(),
    UNIQUE(video_id, frame_id)
);

CREATE TABLE IF NOT EXISTS tag (
    tag_id BIGSERIAL PRIMARY KEY,
    tag_text TEXT UNIQUE NOT NULL,
    tag_normalized TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tag_assignment (
    tag_assignment_id BIGSERIAL PRIMARY KEY,
    tag_id BIGINT NOT NULL REFERENCES tag(tag_id) ON DELETE CASCADE,
    video_id TEXT NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    source_type TEXT NOT NULL CHECK (source_type IN ('bloque', 'segmento', 'frame')),
    source_pk TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS entity (
    entity_id BIGSERIAL PRIMARY KEY,
    canonical_name TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT now(),
    UNIQUE(normalized_name, entity_type)
);

CREATE TABLE IF NOT EXISTS entity_alias (
    alias_id BIGSERIAL PRIMARY KEY,
    entity_id BIGINT NOT NULL REFERENCES entity(entity_id) ON DELETE CASCADE,
    alias_text TEXT NOT NULL,
    alias_normalized TEXT NOT NULL,
    UNIQUE(entity_id, alias_normalized)
);

CREATE TABLE IF NOT EXISTS entity_mention (
    mention_id BIGSERIAL PRIMARY KEY,
    entity_id BIGINT NOT NULL REFERENCES entity(entity_id) ON DELETE CASCADE,
    video_id TEXT NOT NULL REFERENCES video(video_id) ON DELETE CASCADE,
    source_type TEXT NOT NULL CHECK (source_type IN ('segmento', 'bloque', 'frame')),
    source_pk TEXT NOT NULL,
    mention_text TEXT NOT NULL,
    confidence NUMERIC,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ingestion_file_registry (
    file_id BIGSERIAL PRIMARY KEY,
    file_path TEXT NOT NULL,
    file_type TEXT NOT NULL CHECK (file_type IN ('textual_json', 'visual_json')),
    file_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    error_message TEXT,
    ingested_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT now(),
    UNIQUE(file_hash, file_type)
);