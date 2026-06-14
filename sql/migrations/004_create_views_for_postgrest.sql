CREATE UNIQUE INDEX IF NOT EXISTS idx_entity_mention_unique
ON entity_mention(entity_id, video_id, source_type, source_pk, mention_text);

CREATE INDEX IF NOT EXISTS idx_entity_canonical_name_trgm
ON entity USING GIN(canonical_name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_entity_alias_text_trgm
ON entity_alias USING GIN(alias_text gin_trgm_ops);