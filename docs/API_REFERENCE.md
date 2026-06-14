# API Reference - Referencia de API

Documentación completa de todos los endpoints de la API.

## 📋 Tabla de Contenidos

- [Overview](#overview)
- [Authentication](#authentication)
- [Search Endpoints](#search-endpoints)
- [Answer Endpoints](#answer-endpoints)
- [Ingest Endpoints](#ingest-endpoints)
- [Health Endpoints](#health-endpoints)
- [Evaluation Endpoints](#evaluation-endpoints)
- [Error Handling](#error-handling)
- [Rate Limiting](#rate-limiting)
- [Examples](#examples)

---

## Overview

**Base URL:** `http://localhost:8000`

**API Version:** `0.1.0`

**Content-Type:** `application/json`

---

## Authentication

Actualmente sin autenticación. En futuro:
- JWT tokens
- API keys
- OAuth2

---

## Search Endpoints

### POST /search

Busca contenido usando búsqueda híbrida multimodal.

**Endpoint:** 
```
POST /search
```

**Request:**
```json
{
  "query": "string (required, min_length=1)",
  "limit": "integer (optional, default=5, range=1-50)",
  "debug": "boolean (optional, default=true)",
  "max_evidence_items": "integer (optional, default=5, range=1-20)"
}
```

**Response (Success - 200):**
```json
{
  "status": "success",
  "query": "¿En qué videos aparece machine learning?",
  "query_type": "text",
  "execution_time_ms": 245,
  "candidates": [
    {
      "rank": 1,
      "video_id": "550e8400-e29b-41d4-a716-446655440000",
      "video_nombre": "Machine Learning 101",
      "doc_type": "text_segment",
      "source_pk": "650e8400-e29b-41d4-a716-446655440001",
      "text": "En esta lección cubrimos los fundamentos...",
      "timestamp_inicio": 45.5,
      "timestamp_fin": 120.3,
      "rrf_score": 0.0460,
      "sources": ["lexical", "semantic", "entity"],
      "confidence": "alta",
      "tags": ["ML", "tutorial"]
    }
  ],
  "answer": "En 'Machine Learning 101':\n  [00:00:45] En esta lección cubrimos...",
  "stats": {
    "total_candidates_considered": 150,
    "final_results": 1,
    "average_confidence": "alta"
  }
}
```

**Response (Compact Mode - debug=false):**
```json
{
  "status": "success",
  "query": "¿En qué videos aparece machine learning?",
  "query_type": "text",
  "answer": "En 'Machine Learning 101':\n  [00:00:45] En esta lección cubrimos...",
  "evidence": [
    {
      "video_id": "550e8400-e29b-41d4-a716-446655440000",
      "video_nombre": "Machine Learning 101",
      "relevancia": "alta",
      "segmento": "En esta lección cubrimos...",
      "timestamp": "00:00:45"
    }
  ]
}
```

**Response (Error - 400):**
```json
{
  "status": "error",
  "error_type": "ValidationError",
  "message": "query must have at least 1 character",
  "traceback": "..."
}
```

**Status Codes:**
- `200 OK` - Búsqueda exitosa
- `400 Bad Request` - Request inválido
- `422 Unprocessable Entity` - Validación fallida
- `500 Internal Server Error` - Error del servidor

**Examples:**

=== "Simple Query"
    ```bash
    curl -X POST http://localhost:8000/search \
      -H "Content-Type: application/json" \
      -d '{
        "query": "¿En qué videos se menciona Python?",
        "limit": 5
      }'
    ```

=== "Detailed Query"
    ```bash
    curl -X POST http://localhost:8000/search \
      -H "Content-Type: application/json" \
      -d '{
        "query": "aparece el logo",
        "limit": 10,
        "debug": true,
        "max_evidence_items": 10
      }'
    ```

=== "Compact Mode"
    ```bash
    curl -X POST http://localhost:8000/search \
      -H "Content-Type: application/json" \
      -d '{
        "query": "machine learning",
        "limit": 5,
        "debug": false
      }'
    ```

**Query Types Detected:**
| Pattern | Type | Example |
|---------|------|---------|
| cuántos, cantidad | COUNT | "¿Cuántos videos mencionan IA?" |
| aparece, se ve, visible | VISUAL | "¿Dónde aparece el logo?" |
| menciona, dice, texto | TEXT | "¿Qué dice sobre Python?" |
| (default) | GENERAL | "Cuéntame sobre ML" |

---

## Answer Endpoints

### POST /answer

Genera respuesta textual desde candidatos específicos.

**Endpoint:**
```
POST /answer
```

**Request:**
```json
{
  "query": "string (required)",
  "candidates": [
    {
      "video_id": "uuid",
      "text": "string",
      "timestamp_inicio": "float",
      "confidence": "string"
    }
  ]
}
```

**Response:**
```json
{
  "status": "success",
  "query": "¿Cuándo hablan de redes neuronales?",
  "answer": "Las redes neuronales se mencionan en...",
  "formatted_evidence": [
    {
      "video": "ML 101",
      "timestamp": "00:05:30",
      "text": "...",
      "confidence": "alta"
    }
  ],
  "generation_time_ms": 125
}
```

---

## Ingest Endpoints

### POST /ingest

Ingesta datos de video (textual o visual).

**Endpoint:**
```
POST /ingest
```

**Request (Textual JSON):**
```json
{
  "id": "video_001",
  "video_nombre": "Machine Learning 101",
  "video_type": "textual",
  "segments": [
    {
      "id": "seg_001",
      "texto": "En esta lección cubrimos...",
      "timestamp_inicio": 0.0,
      "timestamp_fin": 30.5
    }
  ],
  "tags": ["tutorial", "ML"],
  "metadata": {
    "duration": 3600,
    "language": "es"
  }
}
```

**Request (Visual JSON):**
```json
{
  "id": "video_002",
  "video_nombre": "Diagrama Demo",
  "video_type": "visual",
  "frames": [
    {
      "frame_id": "frame_001",
      "timestamp": 5.5,
      "description": "Diagrama de red neuronal",
      "ocr_text": "Neural Network Layers"
    }
  ],
  "tags": ["diagram", "visual"]
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Data ingested successfully",
  "video_id": "550e8400-e29b-41d4-a716-446655440000",
  "items_processed": 45,
  "processing_time_ms": 2341,
  "warnings": []
}
```

**Status Codes:**
- `200 OK` - Ingesta exitosa
- `400 Bad Request` - JSON inválido
- `409 Conflict` - Video ya existe
- `500 Internal Server Error` - Error procesamiento

---

## Health Endpoints

### GET /health

Verificar estado de la API.

**Endpoint:**
```
GET /health
```

**Response:**
```json
{
  "status": "ok",
  "app": "video-search-rag",
  "env": "dev",
  "timestamp": "2026-06-13T10:30:45Z"
}
```

**Status Codes:**
- `200 OK` - API disponible
- `503 Service Unavailable` - Base de datos no disponible

---

## Evaluation Endpoints

### GET /evaluate/metrics

Obtener métricas de evaluación del sistema.

**Endpoint:**
```
GET /evaluate/metrics
```

**Query Parameters:**
```
?start_date=2026-06-01
&end_date=2026-06-13
&metric_type=all
```

**Response:**
```json
{
  "status": "success",
  "period": {
    "start": "2026-06-01",
    "end": "2026-06-13"
  },
  "metrics": {
    "total_queries": 1234,
    "average_response_time_ms": 245,
    "average_confidence": 0.82,
    "success_rate": 0.95,
    "top_query_types": {
      "general": 0.45,
      "text": 0.35,
      "visual": 0.15,
      "count": 0.05
    }
  },
  "search_metrics": {
    "lexical_avg_score": 0.72,
    "semantic_avg_score": 0.78,
    "entity_avg_score": 0.85,
    "visual_avg_score": 0.68
  }
}
```

---

## Error Handling

### Error Response Format

```json
{
  "status": "error",
  "error_type": "ExceptionClassName",
  "message": "Error description",
  "traceback": "Full traceback (debug mode only)",
  "timestamp": "2026-06-13T10:30:45Z"
}
```

### Common Error Types

| Error | Status | Meaning |
|-------|--------|---------|
| `ValidationError` | 422 | Request no cumple schema |
| `DatabaseError` | 500 | Error conectando a BD |
| `EmbeddingError` | 500 | Error generando embeddings |
| `NotFoundError` | 404 | Recurso no encontrado |
| `TimeoutError` | 504 | Query tardó demasiado |

### Example Error

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"limit": 100}'  # falta "query"
```

**Response:**
```json
{
  "status": "error",
  "error_type": "ValidationError",
  "message": "field required: query",
  "details": {
    "loc": ["body", "query"],
    "type": "value_error.missing",
    "ctx": {"missing": true}
  }
}
```

---

## Rate Limiting

Actualmente sin límite de rate. En futuro:

```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1623456789
```

---

## Examples

### Example 1: Simple Search

```bash
#!/bin/bash

curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "¿Qué se dice sobre machine learning?",
    "limit": 3,
    "debug": false
  }' | jq .
```

**Output:**
```json
{
  "status": "success",
  "query": "¿Qué se dice sobre machine learning?",
  "query_type": "text",
  "answer": "En varios videos se menciona machine learning...",
  "evidence": [
    {
      "video_id": "550e8400-e29b-41d4-a716-446655440000",
      "video_nombre": "ML Basics",
      "relevancia": "alta",
      "segmento": "Machine learning es una rama...",
      "timestamp": "00:02:15"
    }
  ]
}
```

### Example 2: Count Query

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "¿Cuántos videos mencionan Python?",
    "limit": 10
  }' | jq .
```

### Example 3: Visual Query

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "¿Dónde aparece el diagrama de arquitectura?",
    "limit": 5,
    "debug": true
  }' | jq .
```

### Example 4: Ingest Video

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "id": "python_101",
    "video_nombre": "Python para Principiantes",
    "video_type": "textual",
    "segments": [
      {
        "id": "seg_1",
        "texto": "Bienvenido a Python. Hoy aprenderemos...",
        "timestamp_inicio": 0.0,
        "timestamp_fin": 30.0
      }
    ],
    "tags": ["python", "tutorial", "principiantes"]
  }' | jq .
```

---

## OpenAPI / Swagger

La API incluye documentación interactiva:

**Swagger UI:** `http://localhost:8000/docs`

**ReDoc:** `http://localhost:8000/redoc`

**OpenAPI JSON:** `http://localhost:8000/openapi.json`

---

**Última actualización:** Junio 2026
