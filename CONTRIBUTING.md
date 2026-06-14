# Guía de Contribución - CONTRIBUTING

¡Gracias por tu interés en contribuir a Consultas OpenWebUI! 

## 📋 Tabla de Contenidos

- [Código de Conducta](#código-de-conducta)
- [Cómo Empezar](#cómo-empezar)
- [Proceso de Contribución](#proceso-de-contribución)
- [Estándares de Código](#estándares-de-código)
- [Testing](#testing)
- [Documentación](#documentación)
- [Pull Requests](#pull-requests)
- [Reportar Bugs](#reportar-bugs)
- [Sugerir Features](#sugerir-features)

---

## Código de Conducta

Este proyecto adhiere a un código de conducta inclusivo. Por favor, sé respetuoso y constructivo en todas las interacciones.

---

## Cómo Empezar

### 1. Fork el Repositorio
```bash
git clone https://github.com/tu-usuario/Consultas_OpenwebUI.git
cd Consultas_OpenwebUI
git remote add upstream https://github.com/original/Consultas_OpenwebUI.git
```

### 2. Crear Rama Feature
```bash
git checkout -b feature/nombre-descriptivo
```

### 3. Setup Local
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt

docker-compose up -d postgres qdrant
python scripts/run_migrations.py
```

---

## Proceso de Contribución

### 1. Identificar Problema
- Revisar [Issues](https://github.com/...)
- Abrir Issue antes de hacer cambios grandes
- Etiquetar apropiadamente

### 2. Crear Rama
```bash
git checkout -b fix/issue-123-descripcion
# o
git checkout -b feature/nueva-busqueda
```

### 3. Hacer Cambios
```bash
# Código limpio y testeable
git add .
git commit -m "feat: descripción clara del cambio"
```

### 4. Sync con Upstream
```bash
git fetch upstream
git rebase upstream/main
```

### 5. Push y PR
```bash
git push origin feature/nombre
# Abrir Pull Request con descripción detallada
```

---

## Estándares de Código

### Python Style Guide (PEP 8)

```python
# ✅ BIEN
def search_entities(
    query: str,
    top_k: int = 30,
    filters: dict[str, Any] | None = None
) -> list[SearchResult]:
    """
    Busca entidades en la base de datos.
    
    Args:
        query: Texto de búsqueda normalizado
        top_k: Número máximo de resultados
        filters: Filtros opcionales (video_id, entity_type, etc)
    
    Returns:
        Lista de resultados ordenados por relevancia
    
    Raises:
        ValueError: Si query está vacío
        DatabaseError: Si la conexión falla
    """
    if not query:
        raise ValueError("Query no puede estar vacío")
    
    # Lógica aquí
    return results


# ❌ EVITAR
def search_entities(query, top_k=30):
    result = []
    # Sin type hints
    # Sin docstring
    # Sin validación
    return result
```

### Naming Conventions

```python
# Funciones: snake_case
def calculate_rrf_score():
    pass

# Clases: PascalCase
class SearchResult:
    pass

# Constantes: UPPER_SNAKE_CASE
MAX_RESULTS = 50
DEFAULT_TIMEOUT_MS = 5000

# Privadas: _leading_underscore
def _normalize_scores():
    pass
```

### Type Hints (Obligatorio)

```python
from typing import Any, Optional, Union

# ✅ BIEN
def process_text(
    text: str,
    language: str = "es",
    clean: bool = True
) -> dict[str, Any]:
    return {}

# ❌ EVITAR
def process_text(text, language="es", clean=True):
    return {}
```

### Docstrings (Google Style)

```python
def calculate_confidence(sources: list[str]) -> str:
    """
    Calcula nivel de confianza según fuentes de resultado.
    
    Utiliza lógica de validación cruzada:
    - Alta: múltiples fuentes complementarias
    - Media: una fuente significativa
    - Baja: fuente única
    
    Args:
        sources: Lista de nombres de fuentes (lexical, semantic, etc)
    
    Returns:
        Nivel de confianza: 'alta', 'media' o 'baja'
    
    Example:
        >>> calculate_confidence(['lexical', 'entity'])
        'alta'
        >>> calculate_confidence(['semantic'])
        'media'
    """
    pass
```

### Imports

```python
# ✅ ORDEN CORRECTO
# 1. Standard library
import os
import json
from typing import Any

# 2. Third party
from fastapi import FastAPI, APIRouter
from pydantic import BaseModel

# 3. Local
from app.core.config import settings
from app.db.postgres import get_connection

# ❌ EVITAR
from app import *
import numpy, pandas, requests  # No hacer imports múltiples en una línea
```

---

## Testing

### Tests Unitarios

```python
# tests/unit/test_normalization.py

import pytest
from app.normalization.text_cleaner import normalize_text

class TestTextCleaner:
    
    def test_normalize_text_lowercase(self):
        """Convierte a minúsculas"""
        assert normalize_text("MACHINE LEARNING") == "machine learning"
    
    def test_normalize_text_remove_accents(self):
        """Elimina acentos"""
        assert normalize_text("México") == "mexico"
    
    def test_normalize_text_empty(self):
        """Maneja strings vacíos"""
        assert normalize_text("") == ""
    
    def test_normalize_text_special_chars(self):
        """Maneja caracteres especiales"""
        result = normalize_text("¿Hola!")
        assert "¿" not in result
        assert "!" not in result
```

### Ejecución de Tests

```bash
# Todos los tests
pytest tests/ -v

# Tests específicos
pytest tests/unit/test_normalization.py -v

# Con cobertura
pytest --cov=app tests/

# Solo fallos
pytest tests/ --lf

# Modo watch
pytest-watch tests/
```

### Coverage Requerido

- Mínimo 80% para código nuevo
- Core modules: 90%+
- Exclude: migrations, config, scripts

---

## Documentación

### Nuevos Módulos

Crear docstring en cabecera del archivo:

```python
"""
Module: app/retrieval/custom_search.py

Implementa búsqueda personalizada para casos de uso específicos.

Classes:
    CustomSearcher: Orquestador principal

Functions:
    execute_custom_search: Punto de entrada público

Example:
    >>> from app.retrieval.custom_search import execute_custom_search
    >>> results = execute_custom_search("query", top_k=10)
"""

from typing import Any

# ... rest of module
```

### Actualizar README

Si tu feature afecta usuarios:

1. Actualizar tabla de contenidos
2. Agregar sección en "Uso"
3. Incluir ejemplos de código
4. Documentar configuración nueva

### Actualizar Documentación de Arquitectura

Si cambias flujo o agregas componentes:

1. Editar `docs/architecture.md`
2. Actualizar diagramas
3. Documentar nuevos endpoints
4. Incluir decisiones de diseño

---

## Pull Requests

### Descripción de PR

```markdown
## Descripción

Breve descripción del cambio.

## Tipo de Cambio

- [x] Bug fix (cambio no-breaking que arregla un issue)
- [ ] Nueva feature (cambio no-breaking que agrega funcionalidad)
- [ ] Breaking change (fix o feature que causa incompatibilidad)

## Cómo fue testeado

Describe los tests realizados:
- [ ] Test A
- [ ] Test B

## Checklist

- [ ] Mi código sigue los estándares de estilo del proyecto
- [ ] He realizado self-review de mi código
- [ ] He comentado código complejo
- [ ] He actualizado documentación relevante
- [ ] He agregado tests que prueban mi fix/feature
- [ ] Tests nuevos y existentes pasan localmente

## Cambios en Dependencias

- [ ] No hay cambios en dependencias
- [ ] Agregué/actualicé: [listar]

## Screenshots (si aplica)

[Opcional]
```

### Criterios de Aceptación

- ✅ Code review aprobado
- ✅ Tests pasan (mínimo 80% coverage)
- ✅ Documentación actualizada
- ✅ No breaking changes
- ✅ Commits limpios y bien organizados

---

## Reportar Bugs

### Template de Issue

```markdown
## Descripción

Descripción clara del bug.

## Steps para Reproducir

1. Paso 1
2. Paso 2
3. Paso 3

## Comportamiento Esperado

Qué debería pasar.

## Comportamiento Real

Qué pasó en realidad.

## Logs/Traceback

```
[Pegar error aquí]
```

## Environment

- OS: [e.g. Windows 10]
- Python: [e.g. 3.11.2]
- Docker: [e.g. 24.0.0]

## Contexto Adicional

Información extra que pueda ayudar.
```

---

## Sugerir Features

### Template de Feature Request

```markdown
## Descripción

Descripción clara de la feature deseada.

## Problema que Resuelve

Qué problema o limitación existe actualmente.

## Solución Propuesta

Cómo debería implementarse.

## Alternativas Consideradas

Otras soluciones posibles.

## Contexto Adicional

Impacto, ejemplos de uso, etc.
```

---

## Convenciones de Commits

### Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- **feat**: Nueva feature
- **fix**: Bug fix
- **docs**: Cambios en documentación
- **style**: Cambios de formato (sin lógica)
- **refactor**: Refactorización de código
- **perf**: Mejoras de performance
- **test**: Tests nuevos o actualización
- **chore**: Cambios en build, deps, etc.

### Ejemplos

```bash
# Feature
git commit -m "feat(retrieval): agregar búsqueda visual"

# Bug fix
git commit -m "fix(api): corregir timeout en queries largas"

# Docs
git commit -m "docs: actualizar arquitectura con nuevo flujo"

# Refactor
git commit -m "refactor(fusion): simplificar RRF scoring"
```

---

## Review Process

### Para Reviewers

Verificar:
- ✅ Código sigue estándares
- ✅ Tests tienen cobertura adecuada
- ✅ Documentación está actualizada
- ✅ No hay breaking changes innecesarios
- ✅ Performance es aceptable

### Para Authors

- Responder a todos los comentarios
- Hacer cambios solicitados
- Re-request review después de cambios
- No mergear sin aprobación

---

## Useful Links

- [Issues](https://github.com/...)
- [Pull Requests](https://github.com/...)
- [Discussions](https://github.com/...)
- [Project Board](https://github.com/...)

---

## Questions?

- 💬 Abre una [Discussion](https://github.com/...)
- 📧 Contacta a maintainers
- 📖 Revisa la documentación

---

**¡Gracias por contribuir! 🙏**
