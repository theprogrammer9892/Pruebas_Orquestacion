CREATE INDEX IF NOT EXISTS idx_segmento_tsv_normalized_expr
ON segmento_textual
USING GIN (
    to_tsvector('spanish', coalesce(contexto_normalizado, ''))
);

CREATE INDEX IF NOT EXISTS idx_frame_tsv_normalized_expr
ON frame_visual
USING GIN (
    to_tsvector('spanish', coalesce(description_normalizada, ''))
);