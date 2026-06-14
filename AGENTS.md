# AGENTS.md

## Contexto del proyecto

Este repositorio implementa un sistema de búsqueda y RAG para Open WebUI, videos, audios, documentos, OCR, transcripciones, frames visuales, metadatos, Qdrant, PostgreSQL/PostgREST y generación de respuestas con evidencia.

El sistema debe priorizar exactitud, trazabilidad, permisos, observabilidad, reproducibilidad y calidad de recuperación antes que demos visualmente atractivas pero débiles.

Responder siempre en español, salvo que el usuario pida explícitamente otro idioma.

## Principios arquitectónicos

- Priorizar búsqueda híbrida: full-text/BM25 + embeddings + filtros por metadatos + reranking.
- No asumir que la búsqueda vectorial por sí sola es suficiente.
- Preservar trazabilidad de fuente:
  - video_id
  - chunk_id
  - timestamp_start
  - timestamp_end
  - source_path
  - extraction_method
  - confidence
- Separar claramente:
  - ingesta
  - normalización
  - indexación
  - búsqueda textual
  - búsqueda vectorial
  - filtros
  - reranking
  - construcción de respuesta
  - evaluación
  - observabilidad
- Evitar lógica hardcodeada para colecciones específicas, salvo que esté aislada en configuración.
- No inventar videos, frases, transcripciones, metadatos ni evidencia.
- Si la evidencia es débil, marcar la confianza como baja y explicar la razón.

## Reglas de seguridad

- Nunca imprimir, copiar, resumir ni exponer valores reales de `.env`.
- Nunca modificar `.env` salvo instrucción explícita.
- Usar `.env.example` para documentar variables.
- Nunca commitear credenciales, IPs internas, API keys o tokens.
- Si un cambio requiere una nueva variable de entorno, agregarla solo a `.env.example` con valor placeholder.
- No registrar secretos en logs.
- No ejecutar comandos destructivos sin autorización explícita.

## Estándares de código

- Usar funciones pequeñas con nombres explícitos.
- Agregar docstrings a funciones públicas.
- Validar inputs antes de enviar requests a Qdrant, OpenRouter, OpenAI, PostgreSQL o PostgREST.
- Separar lógica de negocio de clientes HTTP.
- Preferir tipado en Python cuando sea razonable.
- Evitar estado global mutable salvo justificación clara.
- No ocultar excepciones silenciosamente.
- No hacer refactors cosméticos si no corrigen un problema real.

## Expectativas de pruebas

Antes de proponer un cambio final:

- Ejecutar tests si existen.
- Agregar pruebas para:
  - construcción de filtros
  - selección de colección
  - query routing
  - búsqueda textual
  - búsqueda vectorial
  - formateo de respuestas
  - confianza de respuesta
  - trazabilidad
- Para lógica de recuperación, incluir ejemplos determinísticos con salida esperada.
- No afirmar que un cambio funciona si no fue probado. Si no se probó, indicarlo explícitamente.

## Criterios de revisión

Clasificar hallazgos por:

- correctitud
- calidad de recuperación
- seguridad
- rendimiento
- mantenibilidad
- observabilidad
- calidad de datos
- costo
- permisos

Cada hallazgo debe referenciar un archivo, función, módulo o ruta concreta.