CREATE INDEX IF NOT EXISTS idx_video_programa
ON video(programa);

CREATE INDEX IF NOT EXISTS idx_video_categoria
ON video(categoria);

CREATE INDEX IF NOT EXISTS idx_video_origen
ON video(origen);

CREATE INDEX IF NOT EXISTS idx_bloque_video_time
ON bloque(video_id, inicio_segundo, fin_segundo);

CREATE INDEX IF NOT EXISTS idx_segmento_video_time
ON segmento_textual(video_id, inicio_segundo, fin_segundo);

CREATE INDEX IF NOT EXISTS idx_segmento_bloque
ON segmento_textual(bloque_id);

CREATE INDEX IF NOT EXISTS idx_segmento_tsv
ON segmento_textual USING GIN(tsv);

CREATE INDEX IF NOT EXISTS idx_segmento_contexto_trgm
ON segmento_textual USING GIN(contexto_normalizado gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_frame_video_time
ON frame_visual(video_id, frame_segundo);

CREATE INDEX IF NOT EXISTS idx_frame_tsv
ON frame_visual USING GIN(tsv);

CREATE INDEX IF NOT EXISTS idx_frame_description_trgm
ON frame_visual USING GIN(description_normalizada gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_tag_normalized
ON tag(tag_normalized);

CREATE INDEX IF NOT EXISTS idx_tag_assignment_video
ON tag_assignment(video_id);

CREATE INDEX IF NOT EXISTS idx_tag_assignment_source
ON tag_assignment(source_type, source_pk);

CREATE INDEX IF NOT EXISTS idx_entity_normalized
ON entity(normalized_name);

CREATE INDEX IF NOT EXISTS idx_entity_alias_normalized
ON entity_alias(alias_normalized);

CREATE INDEX IF NOT EXISTS idx_entity_mention_video
ON entity_mention(video_id);

CREATE INDEX IF NOT EXISTS idx_entity_mention_source
ON entity_mention(source_type, source_pk);

CREATE INDEX IF NOT EXISTS idx_ingestion_file_registry_hash
ON ingestion_file_registry(file_hash, file_type);