# Arquitectura - Consultas OpenWebUI

## 📐 Diagrama General de Componentes

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CONSULTAS OPENWEBUI                          │
│                    Búsqueda Híbrida y RAG                           │
└─────────────────────────────────────────────────────────────────────┘

                            ┌──────────────┐
                            │  User Query  │
                            └──────┬───────┘
                                   │
                    ┌──────────────▼─────────────────┐
                    │     Query Normalization        │
                    │  (Limpieza, lowercase, etc)    │
                    └──────────────┬─────────────────┘
                                   │
                    ┌──────────────▼──────────────────┐
                    │   Query Router / Classifier     │
                    │ ┌────────────────────────────┐  │
                    │ │ ¿Tipo de consulta?         │  │
                    │ ├─ COUNT (¿cuántos?)         │  │
                    │ ├─ VISUAL (aparece, se ve)   │  │
                    │ ├─ TEXT (menciona, dice)     │  │
                    │ └─ GENERAL (hybrid)          │  │
                    └──────────────┬──────────────────┘
                                   │
        ┌──────────────────────────┼──────────────────────────────┐
        │                          │                              │
   ┌────▼─────┐  ┌────────▼────┐  ┌──────▼────────┐  ┌───────▼────┐
   │  Entity  │  │   Lexical   │  │   Semantic    │  │   Visual   │
   │  Search  │  │   Search    │  │   Search      │  │   Search   │
   │          │  │             │  │               │  │            │
   │(PostgreSQL)│(PostgreSQL)  │  │   (Qdrant)    │  │  (Qdrant)  │
   │          │  │   FTS       │  │  Embeddings   │  │  Frames    │
   └────┬─────┘  └────┬────────┘  └──────┬────────┘  └───────┬────┘
        │             │                  │                   │
        │             │   ┌──────────────┼─────────────────┐ │
        │             │   │              │                 │ │
        │             │   │         Tag Search              │ │
        │             │   │         (PostgreSQL)            │ │
        │             │   │                                 │ │
        └─────────────┼───┼─────────────────────────────────┘ │
                      │   │                                    │
                      └───┼────────────────────────────────────┘
                          │
        ┌─────────────────▼─────────────────┐
        │     Result Fusion (Híbrida)       │
        │ ┌─────────────────────────────┐   │
        │ │ RRF Scoring                 │   │
        │ │ (Reciprocal Rank Fusion)    │   │
        │ │                             │   │
        │ │ RRF = Σ (weight / (k+rank)) │   │
        │ └─────────────────────────────┘   │
        │                                    │
        │ ┌─────────────────────────────┐   │
        │ │ Score Normalization         │   │
        │ │ (Estandariza 0-1)           │   │
        │ └─────────────────────────────┘   │
        │                                    │
        │ ┌─────────────────────────────┐   │
        │ │ Deduplication               │   │
        │ │ (Combina por video+segment) │   │
        │ └─────────────────────────────┘   │
        │                                    │
        │ ┌─────────────────────────────┐   │
        │ │ Confidence Scoring          │   │
        │ │ (Según fuentes)             │   │
        │ └─────────────────────────────┘   │
        └─────────────┬──────────────────────┘
                      │
        ┌─────────────▼──────────────┐
        │  Reranking (Opcional)      │
        │  Re-ordena por relevancia  │
        └─────────────┬──────────────┘
                      │
        ┌─────────────▼──────────────────────┐
        │     Answer Builder                 │
        │ ┌──────────────────────────────┐   │
        │ │ Construcción de Respuesta     │  │
        │ │ Textual desde candidatos      │  │
        │ └──────────────────────────────┘   │
        │ ┌──────────────────────────────┐   │
        │ │ Formateo de Evidencias        │  │
        │ │ Timestamps, segmentos         │  │
        │ └──────────────────────────────┘   │
        └─────────────┬──────────────────────┘
                      │
        ┌─────────────▼──────────────────┐
        │   Response Formatter            │
        │  ┌────────────────────────────┐ │
        │  │ Debug Mode                 │ │
        │  │ (Respuesta completa)       │ │
        │  └────────────────────────────┘ │
        │  ┌────────────────────────────┐ │
        │  │ Compact Mode               │ │
        │  │ (Para OpenWebUI)           │ │
        │  └────────────────────────────┘ │
        └─────────────┬──────────────────┘
                      │
                  ┌───▼────┐
                  │Response │
                  │ to User │
                  └────────┘
```

## 🗄️ Componentes Principales

### 1. Query Router (`app/routing/`)

**Responsabilidad:** Analizar y clasificar consultas

```
Input: "¿En cuántos videos aparece Python?"
        │
        ├─ Detecta patrones: ["cuántos", "aparece"]
        ├─ Identifica palabra clave: "Python"
        ├─ Determina tipo: VISUAL (aparece)
        └─ Output: {
             "query_type": "visual",
             "keyword": "Python",
             "searches_to_run": ["visual", "semantic", "entity"]
           }
```

**Patrones Reconocidos:**
- COUNT: `cuántos`, `cuántas`, `número de`, `cantidad de`
- VISUAL: `aparece`, `aparecen`, `se ve`, `visible`, `imagen`, `frame`
- TEXT: `menciona`, `dice`, `texto`, `transcripción`, `habla de`
- QUOTED: Texto exacto entre comillas

### 2. Búsquedas (`app/retrieval/`)

#### 2.1 Entity Search
```
Busca en tabla "entity" de PostgreSQL
├─ Búsqueda exacta de nombres/conceptos
├─ Indexados por tipo (segmento, bloque, frame)
└─ Scores: relevancia por coincidencia
```

#### 2.2 Lexical Search
```
Búsqueda de texto completo en PostgreSQL
├─ Full-Text Search (FTS) con soporte español
├─ Índices GIN en tabla text_segment
├─ Ranking por TF-IDF
└─ TOP_K=50 candidatos
```

#### 2.3 Semantic Search
```
Búsqueda vectorial en Qdrant
├─ Input: Embedding de query (4096 dims)
├─ Vector Distance: COSINE
├─ TOP_K=50 candidatos
└─ Payloads: video_id, doc_type, texto, timestamp
```

#### 2.4 Visual Search
```
Búsqueda de frames visuales en Qdrant
├─ Búsqueda de embeddings de frames
├─ Filtro por doc_type='visual_frame'
├─ TOP_K=50 candidatos
└─ Retorna: video_id, timestamp, metadata
```

#### 2.5 Tag Search
```
Búsqueda por metadatos en PostgreSQL
├─ Busca en tabla "tag"
├─ JOIN con "video" y "text_segment"
└─ Filtro por valores exactos o parciales
```

### 3. Fusion / Candidature Merger (`app/fusion/`)

**Algoritmo: Reciprocal Rank Fusion (RRF)**

```
Para cada resultado de cada búsqueda:
├─ Asignar rank (posición en resultado)
├─ Calcular RRF score:
│  └─ score = weight / (k + rank)
│     donde k=60 (configurable)
│
└─ Por cada documento único (video_id, doc_type, source_pk):
   ├─ Sumar scores de todas las fuentes que lo devolvieron
   ├─ Registrar qué fuentes lo recuperaron
   └─ Asignar "sources": ["lexical", "semantic"]
```

**Ejemplo:**
```
Resultado de Lexical Search (rank=1):
  score_lexical = 1.0 / (60 + 1) = 0.0163

Resultado de Semantic Search (rank=3):
  score_semantic = 1.0 / (60 + 3) = 0.0159

RRF Total = 0.0163 + 0.0159 = 0.0322
Sources = ["lexical", "semantic"]
```

### 4. Answer Builder (`app/answering/`)

**Flujo:**

```
Candidatos (top-K después de fusion)
  │
  ├─ Text Extraction
  │  └─ Extrae texto relevante de cada candidato
  │
  ├─ Timestamp Formatting
  │  └─ Convierte segundos a HH:MM:SS
  │
  ├─ Context Assembly
  │  └─ Agrupa por video y segmento
  │
  ├─ Confidence Scoring
  │  └─ Calcula confianza según sources
  │     ├─ "alta": entity+lexical O visual+semantic
  │     ├─ "media": solo uno de los pares
  │     └─ "baja": source único
  │
  └─ Response Formatting
     ├─ Modo debug: respuesta completa con metadata
     └─ Modo compacto: respuesta limpia para OpenWebUI
```

## 📊 Flujo de Datos Detallado

### Ingesta

```
JSON Input
  │
  ├─ Validation: Pydantic schema
  │  └─ Verifica estructura (id, segments, tags, etc.)
  │
  ├─ Normalization:
  │  ├─ Text Cleaning (HTML, accents, whitespace)
  │  ├─ Tag Normalization (lowercase, duplicates)
  │  └─ Timestamp Parsing
  │
  ├─ Database Insertion:
  │  ├─ PostgreSQL:
  │  │  ├─ Insert video (video_id, nombre, metadata)
  │  │  ├─ Insert text_segments (texto, timestamp)
  │  │  ├─ Insert entities (detected o provided)
  │  │  └─ Insert tags
  │  │
  │  └─ Qdrant:
  │     ├─ Generate embeddings (OpenRouter)
  │     ├─ Create vectors (4096 dims)
  │     └─ Upsert points con payloads
  │
  └─ File Registry: Mark file as processed
```

### Query Processing

```
Query Input
  │
  ├─ Normalization: lowercase, accents, whitespace
  │
  ├─ Embedding Generation: 
  │  └─ Same model as indexing (Qwen3-8B)
  │
  ├─ Parallel Search Execution:
  │  ├─ Entity Search → top_k=30
  │  ├─ Lexical Search → top_k=50
  │  ├─ Semantic Search → top_k=50 (vector)
  │  ├─ Visual Search → top_k=50 (visual vectors)
  │  └─ Tag Search → top_k=? (metadata)
  │
  ├─ Results Fusion:
  │  ├─ Normalize scores (0-1)
  │  ├─ Apply RRF
  │  ├─ Deduplicate
  │  └─ Calculate confidence
  │
  ├─ Reranking (opcional):
  │  └─ Re-score with reranker model
  │
  ├─ Top-K Selection:
  │  └─ Get top DEFAULT_TOP_K (default=10)
  │
  ├─ Answer Building:
  │  └─ Construct textual response
  │
  └─ Response Formatting:
     ├─ Debug: full metadata
     └─ Compact: user-friendly
```

## 🔌 Interfaces y Contratos

### Base de Datos

#### PostgreSQL
```python
# Connection Pool
from psycopg.pool import ConnectionPool

pool = ConnectionPool(conninfo=DATABASE_URL, max_size=10)
```

#### Qdrant
```python
from qdrant_client import QdrantClient

client = QdrantClient(url=QDRANT_URL)
```

### Embeddings

```python
class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_text(self, text: str) -> list[float]: ...
    
    @abstractmethod
    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...
```

**Implementación:** OpenRouterEmbeddings

### Búsquedas

```python
# Contrato general
def search_X(
    query: str,
    top_k: int = 50,
    filters: dict = None
) -> list[SearchResult]:
    """
    Returns: [
      {
        "video_id": UUID,
        "doc_type": "text_segment" | "visual_frame" | "entity",
        "source_pk": UUID,
        "text": str,
        "score": float (0-1),
        "timestamp": float (seconds),
        "metadata": dict
      },
      ...
    ]
    """
```

## 🔄 Ciclo de Vida de una Consulta

```
1. USER REQUEST (POST /search)
   ├─ Validate: Pydantic schema
   ├─ Extract: query, limit, debug flag
   └─ Normalize: text cleaning

2. ROUTING
   ├─ Classify query type
   ├─ Detect patterns
   └─ Determine search strategy

3. SEARCH EXECUTION (parallelizado)
   ├─ Generate query embedding
   ├─ Execute N búsquedas
   └─ Collect candidates from each

4. FUSION
   ├─ Normalize scores from each search
   ├─ Apply RRF algorithm
   ├─ Deduplicate results
   ├─ Sort by combined score
   └─ Calculate confidence metrics

5. RERANKING (if enabled)
   └─ Re-score top candidates

6. SELECTION
   ├─ Take top DEFAULT_TOP_K results
   └─ Format with full metadata

7. ANSWER GENERATION
   ├─ Extract evidence from candidates
   ├─ Format timestamps
   ├─ Group by video
   └─ Build coherent response text

8. RESPONSE FORMATTING
   ├─ If debug=true: return full response
   ├─ If debug=false: compact mode
   └─ Add execution metadata

9. RETURN TO CLIENT
   └─ JSON response with answer + evidence
```

## 📈 Optimizaciones

### 1. Paralelización
- Búsquedas ejecutadas en paralelo (asyncio)
- Embeddings en batch
- Connection pooling en PostgreSQL

### 2. Indexación
- FTS indexes en PostgreSQL (columna `texto`)
- Vector indexes en Qdrant (HNSW)
- Tag indexes normalizados

### 3. Normalización de Scores
- Todos los scores convergen a [0, 1]
- RRF pondera equitativamente
- Confianza refuerza búsquedas combinadas

### 4. Caching (future)
- Cache de embeddings
- Cache de resultados frecuentes
- TTL configurable

## 🔐 Consideraciones de Seguridad

1. **Inyección SQL**: Usar prepared statements (psycopg)
2. **Validación**: Pydantic para todos los inputs
3. **Rate Limiting**: Implementable en FastAPI
4. **API Key**: OPENROUTER_API_KEY en .env (nunca en logs)

## 📊 Modelo de Datos

Ver [data_model.md](data_model.md) para esquema SQL detallado.

---

**Última actualización:** Junio 2026
