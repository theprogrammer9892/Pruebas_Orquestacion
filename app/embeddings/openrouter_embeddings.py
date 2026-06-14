import time
from typing import Any

import httpx

from app.core.config import settings


class OpenRouterEmbeddingError(RuntimeError):
    """
    Error controlado para fallos de embeddings en OpenRouter.
    """


class OpenRouterEmbeddingClient:
    """
    Cliente síncrono para embeddings vía OpenRouter.

    Usa:
    - endpoint /embeddings
    - batch de textos
    - retries para 429, 500, 502, 503, 504, 529
    """

    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504, 529}

    def __init__(self) -> None:
        self.api_key = settings.OPENROUTER_API_KEY
        self.url = settings.OPENROUTER_EMBED_URL
        self.model = settings.EMBEDDING_MODEL
        self.timeout_seconds = settings.EMBEDDING_TIMEOUT_SECONDS
        self.max_retries = settings.EMBEDDING_MAX_RETRIES
        self.retry_base_seconds = settings.EMBEDDING_RETRY_BASE_SECONDS

        if not self.api_key:
            raise OpenRouterEmbeddingError(
                "OPENROUTER_API_KEY no está configurado en .env"
            )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": settings.OPENROUTER_HTTP_REFERER,
            "X-Title": settings.OPENROUTER_APP_TITLE,
        }

    def _payload(self, texts: list[str]) -> dict[str, Any]:
        return {
            "model": self.model,
            "input": texts,
            "encoding_format": "float",
        }

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Genera embeddings para una lista de textos.

        Mantiene el orden original de entrada.
        """
        clean_texts = [text.strip() for text in texts if text and text.strip()]

        if not clean_texts:
            return []

        payload = self._payload(clean_texts)

        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    response = client.post(
                        self.url,
                        headers=self._headers(),
                        json=payload,
                    )

                if response.status_code in self.RETRYABLE_STATUS_CODES:
                    raise OpenRouterEmbeddingError(
                        f"OpenRouter retryable error "
                        f"{response.status_code}: {response.text[:500]}"
                    )

                if response.status_code >= 400:
                    raise OpenRouterEmbeddingError(
                        f"OpenRouter error {response.status_code}: "
                        f"{response.text[:1000]}"
                    )

                data = response.json()

                if "data" not in data:
                    raise OpenRouterEmbeddingError(
                        f"Respuesta OpenRouter sin campo data: {data}"
                    )

                items = data["data"]

                if len(items) != len(clean_texts):
                    raise OpenRouterEmbeddingError(
                        "OpenRouter devolvió una cantidad de embeddings distinta "
                        f"a la cantidad de textos. textos={len(clean_texts)}, "
                        f"embeddings={len(items)}"
                    )

                # OpenAI-compatible: si viene index, ordenamos por index.
                if all("index" in item for item in items):
                    items = sorted(items, key=lambda item: item["index"])

                embeddings: list[list[float]] = []

                for item in items:
                    embedding = item.get("embedding")

                    if not isinstance(embedding, list):
                        raise OpenRouterEmbeddingError(
                            f"Embedding inválido en item: {item}"
                        )

                    embeddings.append([float(value) for value in embedding])

                return embeddings

            except Exception as exc:
                last_error = exc

                if attempt >= self.max_retries:
                    break

                sleep_seconds = self.retry_base_seconds * attempt
                time.sleep(sleep_seconds)

        raise OpenRouterEmbeddingError(
            f"No se pudo generar embeddings después de "
            f"{self.max_retries} intentos. Último error: {last_error}"
        )

    def embed_query(self, query: str) -> list[float]:
        """
        Genera embedding para una sola query.
        """
        embeddings = self.embed_texts([query])

        if not embeddings:
            raise OpenRouterEmbeddingError("No se generó embedding para la query.")

        return embeddings[0]


embedding_client = OpenRouterEmbeddingClient()