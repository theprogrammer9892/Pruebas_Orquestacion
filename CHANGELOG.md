# Changelog

Todos los cambios notables en este proyecto serán documentados en este archivo.

El formato está basado en [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
y este proyecto adhiere a [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-06-13

### Added

#### Core Features
- ✨ Sistema de búsqueda híbrida multimodal
  - Búsqueda lexical (Full-Text Search en PostgreSQL)
  - Búsqueda semántica (vectorial con Qdrant)
  - Búsqueda de entidades (Named Entity Recognition)
  - Búsqueda visual (embeddings de frames)
  - Búsqueda por tags/metadatos

- ✨ Fusion inteligente de resultados
  - Reciprocal Rank Fusion (RRF) algorithm
  - Normalización de scores
  - Deduplicación automática
  - Cálculo de confianza según fuentes

- ✨ Clasificación automática de queries
  - Detección de tipo: COUNT, VISUAL, TEXT, GENERAL
  - Pattern matching inteligente
  - Routing dinámico de búsquedas

- ✨ Generación de respuestas
  - Answer builder con formato textual
  - Respuestas compactas para OpenWebUI
  - Modo debug para depuración
  - Formateo automático de timestamps

#### Infrastructure
- 🐳 Docker Compose setup completo
  - PostgreSQL 16
  - Qdrant (vector database)
  - PostgREST (auto-generated API)
  - FastAPI application server

- 🗄️ Database schema
  - Tablas: video, text_segment, entity, tag, file_registry
  - Índices optimizados (FTS, HNSW, metadata)
  - Vistas helper para búsquedas combinadas

- 📡 API REST completa
  - POST /search - Búsqueda híbrida
  - POST /answer - Generación de respuestas
  - POST /ingest - Ingesta de datos
  - GET /health - Health check
  - GET /evaluate/metrics - Métricas

#### Configuration
- ⚙️ Pydantic BaseSettings para configuración
- 🔐 Support para variables de entorno
- 📋 Config centralizada en app/core/config.py
- 🎛️ Parámetros ajustables para búsqueda

#### Data Processing
- 📥 Ingesta flexible de JSONs
  - Formato textual (transcripción + timestamps)
  - Formato visual (frames + descripción)
- 🧹 Normalización de datos
  - Text cleaning (HTML, accents, whitespace)
  - Tag normalization
  - Timestamp parsing
- 📑 Batch embeddings generation
  - OpenRouter integration
  - Qwen3-8B embedding model

#### Documentation
- 📖 README comprehensivo con instrucciones
- 📐 Documentación de arquitectura
- 🔄 Documentación de flujo de búsqueda
- 📊 Modelo de datos detallado
- 📡 Referencia de API completa
- 🚀 Quick Start guide
- 🤝 Guía de contribución (CONTRIBUTING.md)

#### Development Tools
- 🧪 Smoke tests para verificación
- 🔧 Scripts de setup (migrations, indexing)
- 📊 Repositorio de ingesta
- 🔄 Rebuild scripts para índices

### Changed
- N/A (first release)

### Deprecated
- N/A

### Removed
- N/A

### Fixed
- N/A

### Security
- Credentials en .env (nunca en código)
- Prepared statements para evitar SQL injection
- Pydantic validation para todos los inputs

### Performance
- Búsquedas paralelas (asyncio)
- Connection pooling en PostgreSQL
- Vector search optimizado (HNSW en Qdrant)
- Índices FTS para texto rápido

---

## [Unreleased]

### Planned Features

#### Short Term (Next Release)
- [ ] Reranking support (multiple reranker backends)
- [ ] Response caching (Redis)
- [ ] Rate limiting
- [ ] Structured logging con context
- [ ] Additional embedding models
- [ ] Query suggestions/autocomplete
- [ ] User feedback loop

#### Medium Term
- [ ] Authentication (JWT, API keys)
- [ ] Multi-language support (autodetect)
- [ ] Advanced filters (date, duration, tags)
- [ ] Batch search API
- [ ] Search history tracking
- [ ] Performance analytics dashboard
- [ ] Export results (CSV, JSON)

#### Long Term
- [ ] Multi-user support
- [ ] Granular access control
- [ ] Custom embeddings model fine-tuning
- [ ] Hybrid on-premise + cloud setup
- [ ] Mobile app
- [ ] Browser extension
- [ ] Integration con OpenWebUI nativa

### Known Issues
- [ ] Performance degrada con >100K videos (needs sharding)
- [ ] No timezone awareness en timestamps
- [ ] Visual search menos accurada que texto
- [ ] Memory usage en embeddings batch puede ser alto

### Breaking Changes
- N/A yet

---

## Release Guidelines

### Version Format
- MAJOR.MINOR.PATCH
- Ej: 0.1.0, 0.2.0, 1.0.0

### When to Bump
- MAJOR: Breaking API changes, major refactors
- MINOR: Nuevo feature sin breaking changes
- PATCH: Bug fix, performance improvement

### Release Checklist
- [ ] Update version in app/core/config.py
- [ ] Update CHANGELOG.md
- [ ] Create git tag (v0.1.0)
- [ ] Create release notes
- [ ] Update documentation
- [ ] Run full test suite
- [ ] Push to main branch

---

## Contributors

### v0.1.0
- Initial release team

### Contributing
Para agregar a esta lista, contribuye al proyecto (ver [CONTRIBUTING.md](CONTRIBUTING.md))

---

## Comparison with Other Solutions

| Feature | Consultas OpenWebUI | Elasticsearch | Weaviate | Milvus |
|---------|-------------------|---------------|----------|--------|
| Hybrid Search | ✅ | ⚠️ | ✅ | ✅ |
| Full-Text Search | ✅ | ✅ | ⚠️ | ⚠️ |
| Vector Search | ✅ | ✅ | ✅ | ✅ |
| Entity Extraction | ✅ | ❌ | ❌ | ❌ |
| RRF Fusion | ✅ | ❌ | ❌ | ❌ |
| Docker Ready | ✅ | ✅ | ✅ | ✅ |
| Easy Setup | ✅ | ⚠️ | ✅ | ⚠️ |
| Cost | 💚 | ⚠️ | ✅ | ✅ |

---

## Semantic Versioning

Given a version number MAJOR.MINOR.PATCH, increment the:

1. MAJOR version when you make incompatible API changes,
2. MINOR version when you add functionality in a backwards compatible manner, and
3. PATCH version when you make backwards compatible bug fixes.

Additional labels for pre-release and build metadata are available as extensions to the MAJOR.MINOR.PATCH format.

---

## Archive

### Ancient History
- Pre-alpha development: Marzo-Mayo 2026
- Initial concept: Febrero 2026

---

**Last Updated:** 2026-06-13

Para reportar cambios, abre un [Issue](https://github.com/...) o [Pull Request](https://github.com/...)
