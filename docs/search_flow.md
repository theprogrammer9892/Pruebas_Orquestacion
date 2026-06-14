# Search Flow - Flujo de Búsqueda

Documento que detalla el flujo completo de una búsqueda en el sistema.

## 📋 Tabla de Contenidos

1. [Overview](#overview)
2. [Fase 1: Request Processing](#fase-1-request-processing)
3. [Fase 2: Query Classification](#fase-2-query-classification)
4. [Fase 3: Search Execution](#fase-3-search-execution)
5. [Fase 4: Result Fusion](#fase-4-result-fusion)
6. [Fase 5: Answer Generation](#fase-5-answer-generation)
7. [Fase 6: Response Formatting](#fase-6-response-formatting)
8. [Examples](#examples)

---

## Overview

```
REQUEST
   ↓
VALIDATION & NORMALIZATION
   ↓
QUERY CLASSIFICATION
   ↓
PARALLEL SEARCH EXECUTION
   ├─ Lexical
   ├─ Semantic
   ├─ Entity
   ├─ Visual
   └─ Tag
   ↓
RESULT FUSION (RRF)
   ↓
RERANKING (optional)
   ↓
ANSWER GENERATION
   ↓
RESPONSE FORMATTING
   ↓
RESPONSE
```

---

## Fase 1: Request Processing

### Input Validation

```http
POST /search HTTP/1.1
Content-Type: application/json

{
  "query": "¿En qué videos se menciona machine learning?",
  "limit": 5,
  "debug": false,
  "max_evidence_items": 3
}
```

### Pydantic Validation
```python
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    limit: int = Field(default=5, ge=1, le=50)
    debug: bool = Field(default=True)
    max_evidence_items: int = Field(default=5, ge=1, le=20)
```

### Text Normalization
```
Input:    "¿En qué videos se menciona  Machine   Learning?"
          │
          ├─ Lowercase:      "¿en qué videos se menciona  machine   learning?"
          ├─ Remove accents: "¿en que videos se menciona  machine   learning?"
          ├─ Extra spaces:   "¿en que videos se menciona machine learning?"
          ├─ Remove punctuation: "en que videos se menciona machine learning"
          │
Output:   "en que videos se menciona machine learning"
```

---

## Fase 2: Query Classification

### Pattern Matching

```python
# app/routing/query_router.py

def route_query(query: str, limit: int) -> SearchResponse:
    normalized = normalize_text(query)
    
    # Check patterns in order of priority
    if _contains_any(normalized, COUNT_PATTERNS):
        return handle_count_query(query, limit)
    
    if _contains_any(normalized, VISUAL_PATTERNS):
        return handle_visual_query(query, limit)
    
    if _contains_any(normalized, TEXT_PATTERNS):
        return handle_text_query(query, limit)
    
    # Default: hybrid search
    return handle_general_query(query, limit)
```

### Pattern Examples

| Patrón | Tipo | Ejemplo |
|--------|------|---------|
| COUNT | `cuántos`, `cuántas`, `número` | "¿Cuántos videos hablan de IA?" |
| VISUAL | `aparece`, `se ve`, `visible` | "¿Dónde aparece el logo?" |
| TEXT | `menciona`, `dice`, `texto` | "¿Qué videos mencionan Python?" |
| QUOTED | `"..."` | "¿Dónde dice \"machine learning\"?" |
| GENERAL | (todo lo demás) | "Cuéntame sobre Python" |

### Output

```python
{
    "query_type": "text",  # TEXT, VISUAL, COUNT, GENERAL
    "searches_to_run": ["lexical", "semantic", "entity"],
    "normalized_query": "en que videos se menciona machine learning",
    "keyword": "machine learning",
    "is_quoted": False
}
```

---

## Fase 3: Search Execution

### 3.1 Embedding Generation

```python
# Generar embedding de query una sola vez
query_embedding = embedding_client.embed_text(
    text="en que videos se menciona machine learning",
    model="qwen/qwen3-embedding-8b"
)
# Output: list[float] de 4096 dimensiones
```

### 3.2 Parallel Execution

Las búsquedas se ejecutan en paralelo usando asyncio:

```python
async def hybrid_search(query: str, top_k: int = 10):
    query_embedding = await generate_embedding(query)
    
    results = await asyncio.gather(
        entity_search(query, top_k=entity_top_k),
        lexical_search(query, top_k=lexical_top_k),
        semantic_search(query_embedding, top_k=vector_top_k),
        visual_search(query_embedding, top_k=visual_top_k),
        tag_search(query, top_k=50)
    )
    
    # results = [entity_results, lexical_results, ...]
    return results
```

### 3.3 Individual Search Details

#### Entity Search
```sql
-- PostgreSQL: Busca entidades nombradas
SELECT 
    e.id,
    e.video_id,
    e.entity_text,
    e.source_type,
    e.confidence,
    v.video_nombre,
    CASE e.source_type
        WHEN 'segmento' THEN 'text_segment'
        WHEN 'bloque' THEN 'block_entity'
        WHEN 'frame' THEN 'visual_frame'
        ELSE 'entity'
    END as doc_type
FROM entity e
JOIN video v ON e.video_id = v.video_id
WHERE e.entity_text ILIKE '%machine%' 
   OR e.entity_text ILIKE '%learning%'
ORDER BY e.confidence DESC
LIMIT 30;
```

#### Lexical Search (FTS)
```sql
-- PostgreSQL: Full-Text Search
SELECT 
    ts.id,
    ts.video_id,
    ts.texto,
    ts.timestamp_inicio,
    ts.timestamp_fin,
    v.video_nombre,
    ts_rank(to_tsvector('spanish', ts.texto), 
            plainto_tsquery('spanish', 'machine learning')) as score,
    'text_segment' as doc_type
FROM text_segment ts
JOIN video v ON ts.video_id = v.video_id
WHERE to_tsvector('spanish', ts.texto) @@ 
      plainto_tsquery('spanish', 'machine learning')
ORDER BY score DESC
LIMIT 50;
```

#### Semantic Search (Qdrant)
```python
# Qdrant: Búsqueda vectorial
results = qdrant_client.search(
    collection_name="video_search_hybrid",
    query_vector=query_embedding,  # [4096 floats]
    query_filter=models.Filter(
        must=[
            models.HasIdCondition(has_id=[...])
        ]
    ),
    limit=50,
    score_threshold=0.5
)

# Results:
# [
#   {
#     "id": "point_id",
#     "score": 0.85,
#     "payload": {
#       "video_id": "vid_123",
#       "doc_type": "text_segment",
#       "text": "...",
#       "timestamp": 123.45
#     }
#   },
#   ...
# ]
```

#### Visual Search (Qdrant)
```python
# Similar a semantic pero filtrado por doc_type='visual_frame'
results = qdrant_client.search(
    collection_name="video_search_hybrid",
    query_vector=query_embedding,
    query_filter=models.Filter(
        must=[
            models.FieldCondition(
                key="doc_type",
                match=models.MatchValue(value="visual_frame")
            )
        ]
    ),
    limit=50
)
```

#### Tag Search
```sql
-- PostgreSQL: Búsqueda por tags
SELECT DISTINCT
    ts.id,
    ts.video_id,
    ts.texto,
    ts.timestamp_inicio,
    ts.timestamp_fin,
    v.video_nombre,
    1.0 as score,
    'text_segment' as doc_type
FROM text_segment ts
JOIN video v ON ts.video_id = v.video_id
JOIN video_tag vt ON v.video_id = vt.video_id
JOIN tag t ON vt.tag_id = t.id
WHERE LOWER(t.tag_name) = 'machine learning'
      OR LOWER(t.tag_name) LIKE 'ml%'
LIMIT 50;
```

---

## Fase 4: Result Fusion

### 4.1 Normalización de Scores

Cada fuente devuelve scores en diferentes rangos, se normalizan a [0, 1]:

```python
def normalize_scores(results: list[dict], source: str) -> list[dict]:
    """Normaliza scores de [0, ∞] a [0, 1]"""
    if not results:
        return []
    
    max_score = max(r.get("score", 0) for r in results)
    
    if max_score == 0:
        return results
    
    for result in results:
        result["score"] = result.get("score", 0) / max_score
        result["source"] = source
    
    return results
```

**Ejemplo:**
```
Entity Search:     confidence: 0.95      →  normalized: 0.95
Lexical Search:    ts_rank: 0.42         →  normalized: 1.0 (es el máximo)
Semantic Search:   vector_score: 0.87    →  normalized: 0.87
Visual Search:     vector_score: 0.62    →  normalized: 0.62
```

### 4.2 Reciprocal Rank Fusion (RRF)

```python
def _rrf_score(rank: int, weight: float) -> float:
    """
    RRF = weight / (k + rank)
    
    Donde:
    - rank: posición en resultado (0-indexed)
    - k: parámetro de amortiguación (default=60)
    - weight: importancia relativa de la fuente
    """
    return weight * (1.0 / (settings.RRF_K + rank))
```

**Cálculo Paso a Paso:**

```
Resultado: {
  "video_id": "vid_123",
  "doc_type": "text_segment",
  "source_pk": "seg_456"
}

Recuperado en:
1. Lexical Search en posición 5
   RRF_lexical = 1.0 / (60 + 5) = 1/65 = 0.0154

2. Semantic Search en posición 8
   RRF_semantic = 1.0 / (60 + 8) = 1/68 = 0.0147

3. Entity Search en posición 3
   RRF_entity = 1.0 / (60 + 3) = 1/63 = 0.0159

Total RRF Score = 0.0154 + 0.0147 + 0.0159 = 0.0460
Sources = ["lexical", "semantic", "entity"]
Confidence = "alta" (múltiples fuentes)
```

### 4.3 Deduplicación

Combina resultados del mismo documento:

```python
def _make_result_key(row: dict) -> tuple[str, str, str]:
    """Clave única para deduplicación"""
    video_id = str(row.get("video_id") or "")
    doc_type = str(row.get("doc_type") or "")
    source_pk = str(row.get("source_pk") or "")
    return (video_id, doc_type, source_pk)

# Merge
merged = {}
for result in all_results:
    key = _make_result_key(result)
    if key not in merged:
        merged[key] = result
        merged[key]["sources"] = [result.get("source")]
    else:
        merged[key]["sources"].append(result.get("source"))
        merged[key]["rrf_score"] += result.get("rrf_score", 0)
```

### 4.4 Confidence Scoring

Calcula confianza según combinación de fuentes:

```python
def _estimate_confidence(row: dict) -> str:
    sources = set(row.get("sources") or [])
    
    # Alta confianza: búsquedas complementarias
    if "entity" in sources and "lexical" in sources:
        return "alta"
    
    if "visual" in sources and "semantic" in sources:
        return "alta"
    
    if "entity" in sources:  # Entidades siempre son altas
        return "alta"
    
    # Media confianza: una fuente
    if "lexical" in sources or "visual" in sources:
        return "media"
    
    if "semantic" in sources:
        return "media"
    
    return "baja"
```

**Lógica:**
- **Alta**: Confirmación desde múltiples ángulos (lexical + entity, visual + semantic)
- **Media**: Encontrado en búsquedas significativas pero single source
- **Baja**: Encontrado en una sola fuente

### 4.5 Output de Fusion

```python
[
  {
    "rank": 1,
    "video_id": "vid_123",
    "video_nombre": "Machine Learning 101",
    "doc_type": "text_segment",
    "source_pk": "seg_456",
    "text": "En esta lección cubrimos los fundamentos de machine learning...",
    "timestamp_inicio": 45.5,
    "timestamp_fin": 120.3,
    "rrf_score": 0.0460,
    "sources": ["lexical", "semantic", "entity"],
    "confidence": "alta",
    "tags": ["ML", "tutorial"]
  },
  {
    "rank": 2,
    "video_id": "vid_124",
    ...
  }
]
```

---

## Fase 5: Answer Generation

### 5.1 Evidence Extraction

```python
def build_answer(candidates: list[dict]) -> str:
    """Construye respuesta textual desde candidatos"""
    
    # Agrupar por video
    by_video = {}
    for candidate in candidates:
        vid = candidate["video_id"]
        if vid not in by_video:
            by_video[vid] = {
                "video_nombre": candidate["video_nombre"],
                "segments": []
            }
        by_video[vid]["segments"].append(candidate)
    
    # Construir respuesta
    parts = []
    for vid, data in by_video.items():
        parts.append(f"En '{data['video_nombre']}':")
        for seg in data["segments"]:
            ts = _format_timestamp(seg["timestamp_inicio"])
            parts.append(f"  [{ts}] {seg['text']}")
    
    return "\n".join(parts)
```

### 5.2 Timestamp Formatting

```python
def _format_timestamp(seconds: float) -> str:
    """Convierte segundos a HH:MM:SS"""
    total = int(float(seconds))
    hours = total // 3600
    minutes = (total % 3600) // 60
    secs = total % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

# Ejemplos
_format_timestamp(0.0)     # "00:00:00"
_format_timestamp(45.5)    # "00:00:45"
_format_timestamp(3661.2)  # "01:01:01"
```

---

## Fase 6: Response Formatting

### 6.1 Debug Mode (debug=true)

```json
{
  "status": "success",
  "query": "¿En qué videos se menciona machine learning?",
  "query_type": "text",
  "execution_time_ms": 245,
  "candidates": [
    {
      "rank": 1,
      "video_id": "vid_123",
      "video_nombre": "Machine Learning 101",
      "doc_type": "text_segment",
      "text": "En esta lección cubrimos...",
      "timestamp_inicio": 45.5,
      "timestamp_fin": 120.3,
      "rrf_score": 0.0460,
      "sources": ["lexical", "semantic", "entity"],
      "confidence": "alta"
    }
  ],
  "answer": "En 'Machine Learning 101':\n  [00:00:45] En esta lección cubrimos...",
  "stats": {
    "total_candidates_considered": 150,
    "final_results": 5,
    "average_confidence": "alta"
  }
}
```

### 6.2 Compact Mode (debug=false)

```json
{
  "status": "success",
  "query": "¿En qué videos se menciona machine learning?",
  "answer": "En 'Machine Learning 101':\n  [00:00:45] En esta lección cubrimos...",
  "evidence": [
    {
      "video_id": "vid_123",
      "video_nombre": "Machine Learning 101",
      "relevancia": "alta",
      "segmento": "En esta lección cubrimos...",
      "timestamp": "00:00:45"
    }
  ],
  "query_type": "text"
}
```

---

## Examples

### Ejemplo 1: COUNT Query

```
Query: "¿Cuántos videos mencionan Python?"

1. Clasificación: COUNT
   → _contains_any(query, COUNT_PATTERNS) = True

2. Búsquedas ejecutadas:
   - Entity Search: busca "Python" como entidad
   - Lexical Search: busca "Python" en textos
   - Visual Search: (opcional) busca frames con "Python"

3. Fusion:
   - Deduplica por video (no por segmento)
   - Cuenta videos únicos

4. Respuesta:
   - Modo debug: lista candidatos + metadata
   - Modo compacto: "Python se menciona en 7 videos"
```

### Ejemplo 2: VISUAL Query

```
Query: "¿Dónde aparece el logo?"

1. Clasificación: VISUAL
   → _contains_any(query, VISUAL_PATTERNS) = True

2. Búsquedas ejecutadas (prioridad visual):
   - Visual Search (embeddings de frames)
   - Semantic Search (natural, comprende "logo")
   - Entity Search (puede tener "logo" como entidad)

3. Resultado:
   [
     {
       "video_id": "vid_456",
       "timestamp_inicio": 5.2,
       "doc_type": "visual_frame",
       "confidence": "alta",
       "sources": ["visual", "semantic"]
     }
   ]

4. Respuesta:
   "El logo aparece en 'Video Nombre' en el segundo 5:02"
```

### Ejemplo 3: GENERAL Query

```
Query: "Cuéntame sobre redes neuronales"

1. Clasificación: GENERAL
   → No coincide con ningún patrón específico

2. Búsquedas ejecutadas (todas):
   - Entity Search
   - Lexical Search
   - Semantic Search (principal)
   - Visual Search
   - Tag Search

3. Fusion:
   - RRF combina todas las fuentes
   - Resultados con múltiples fuentes > confidence "alta"

4. Respuesta:
   Respuesta detallada combinando texto y evidencia visual
```

---

**Última actualización:** Junio 2026
