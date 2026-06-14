# Quick Start - Guía Rápida de Inicio

Inicia con Consultas OpenWebUI en 5 minutos.

## 📋 Requisitos Previos

- Docker y Docker Compose instalados
- Python 3.11+ (opcional, para desarrollo)
- OpenRouter API key (obtener en https://openrouter.ai/)

## 🚀 5 Pasos para Empezar

### Paso 1: Clonar Repositorio

```bash
git clone https://github.com/tu-org/Consultas_OpenwebUI.git
cd Consultas_OpenwebUI
```

### Paso 2: Configurar Entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar .env y agregar tu OpenRouter API key
# OPENROUTER_API_KEY=sk-or-xxxx...
```

En Windows:
```bash
copy .env.example .env
# Editar en Notepad o tu editor favorito
```

### Paso 3: Iniciar Servicios

```bash
# Iniciar PostgreSQL, Qdrant y PostgREST
docker-compose up -d postgres qdrant postgrest

# Esperar 10-15 segundos...

# Construir e iniciar API
docker-compose up --build api
```

Verás:
```
api_1  | INFO:     Uvicorn running on http://0.0.0.0:8000
api_1  | INFO:     Application startup complete
```

### Paso 4: Crear Base de Datos

En otra terminal:

```bash
# Ejecutar migraciones
docker exec video_search_api python scripts/run_migrations.py

# Crear índices Qdrant
docker exec video_search_api python scripts/create_qdrant_collection.py

# Crear índices de payload
docker exec video_search_api python scripts/create_qdrant_payload_indexes.py
```

### Paso 5: ¡Buscar!

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "¿En qué videos se menciona Python?",
    "limit": 5,
    "debug": false
  }'
```

**Response esperado:**
```json
{
  "status": "success",
  "query": "¿En qué videos se menciona Python?",
  "answer": "No hay resultados aún (base de datos vacía)",
  "evidence": []
}
```

## 📤 Cargar Datos

### Opción 1: Ingesta Manual

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "id": "video_001",
    "video_nombre": "Python Tutorial",
    "video_type": "textual",
    "segments": [
      {
        "id": "seg_1",
        "texto": "Python es un lenguaje de programación versátil",
        "timestamp_inicio": 0.0,
        "timestamp_fin": 30.0
      }
    ],
    "tags": ["python", "tutorial"]
  }'
```

### Opción 2: Desde Script

1. Coloca tus JSONs en `data/raw/`
2. Ejecuta:

```bash
docker exec video_search_api python scripts/ingest_all.py
```

**Formato JSON esperado:**
```json
{
  "id": "video_001",
  "video_nombre": "Mi Video",
  "segments": [
    {
      "id": "seg_1",
      "texto": "Contenido...",
      "timestamp_inicio": 0.0,
      "timestamp_fin": 30.0
    }
  ],
  "tags": ["tag1", "tag2"]
}
```

## 🔍 Pruebar la API

### Health Check

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "ok",
  "app": "video-search-rag",
  "env": "dev"
}
```

### Búsqueda Simple

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "python",
    "limit": 5,
    "debug": true
  }'
```

### Búsqueda Visual

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "¿Dónde aparece el diagrama?",
    "limit": 3
  }'
```

### Búsqueda de Cantidades

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "¿Cuántos videos mencionan machine learning?",
    "limit": 10
  }'
```

## 📖 Acceder a Documentación Interactiva

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## 🧪 Verificar Instalación

```bash
# Todos los servicios en up
docker-compose ps

# Verificar conexiones
docker exec video_search_api python scripts/smoke_test_connections.py

# Verificar Qdrant
docker exec video_search_api python scripts/smoke_test_qdrant_status.py

# Verificar base de datos
docker exec video_search_api python scripts/smoke_test_db_counts.py
```

## 🛑 Detener Servicios

```bash
docker-compose down
```

## 🔧 Troubleshooting Rápido

### "Connection refused" a PostgreSQL

```bash
# Reiniciar
docker-compose down
docker-compose up -d postgres qdrant postgrest

# Esperar 15 segundos
sleep 15

# Reintentar
docker-compose up --build api
```

### "Qdrant collection not found"

```bash
docker exec video_search_api python scripts/create_qdrant_collection.py
docker exec video_search_api python scripts/create_qdrant_payload_indexes.py
```

### "OPENROUTER_API_KEY not set"

```bash
# Editar .env
OPENROUTER_API_KEY=sk-or-xxxx...

# Reiniciar API
docker-compose restart api
```

### Ver logs

```bash
# API logs
docker-compose logs api -f

# PostgreSQL logs
docker-compose logs postgres -f

# Todos los logs
docker-compose logs -f
```

## 📚 Próximos Pasos

1. **Leer documentación completa:** [README.md](../README.md)
2. **Entender arquitectura:** [docs/architecture.md](../docs/architecture.md)
3. **Explorar API:** [docs/API_REFERENCE.md](../docs/API_REFERENCE.md)
4. **Contribuir:** [CONTRIBUTING.md](../CONTRIBUTING.md)

## 💡 Ejemplo Completo

```bash
#!/bin/bash

# 1. Iniciar servicios
echo "Iniciando servicios..."
docker-compose up -d postgres qdrant postgrest

# 2. Esperar a que PostgreSQL esté listo
sleep 15

# 3. Construir e iniciar API
docker-compose up -d api

# 4. Esperar a que API esté lista
sleep 5

# 5. Crear base de datos
echo "Creando base de datos..."
docker exec video_search_api python scripts/run_migrations.py
docker exec video_search_api python scripts/create_qdrant_collection.py

# 6. Ingestar datos
echo "Ingestionando datos..."
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "id": "intro",
    "video_nombre": "Introducción",
    "segments": [
      {
        "id": "1",
        "texto": "Bienvenido a este tutorial",
        "timestamp_inicio": 0,
        "timestamp_fin": 10
      }
    ]
  }'

# 7. Hacer búsqueda
echo "Haciendo búsqueda..."
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "tutorial", "limit": 5}'

echo "¡Listo!"
```

Guarda como `quick_start.sh` y ejecuta:
```bash
chmod +x quick_start.sh
./quick_start.sh
```

## 🎯 Casos de Uso Comunes

### Buscar videos sobre un tema
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning"}'
```

### Buscar momentos específicos
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "¿En qué segundo hablan de redes neuronales?"}'
```

### Contar videos
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "¿Cuántos videos mencionan Python?"}'
```

### Búsqueda visual
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "¿Dónde aparece el logo?"}'
```

## 📊 Dashboard (Futuro)

Próximamente:
- Dashboard de búsquedas
- Analytics de uso
- Visualización de videos
- Admin panel

## ❓ ¿Necesitas Ayuda?

1. Revisa [FAQ](../docs/FAQ.md) (si existe)
2. Lee [TROUBLESHOOTING](../docs/TROUBLESHOOTING.md) (si existe)
3. Abre un [Issue](https://github.com/...)
4. Lee la [Documentación Completa](../README.md)

---

**¡Ya estás listo para usar Consultas OpenWebUI! 🎉**
