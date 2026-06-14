import traceback
from typing import Any

from fastapi import APIRouter
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field

from app.answering.compact_response import compact_search_response
from app.routing.query_router import route_query


router = APIRouter(
    prefix="/search",
    tags=["search"],
)


class SearchRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        description="Pregunta o consulta del usuario.",
    )
    limit: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Cantidad máxima de resultados a devolver.",
    )
    debug: bool = Field(
        default=True,
        description=(
            "Si es true devuelve la respuesta completa para depuración. "
            "Si es false devuelve una respuesta compacta para OpenWebUI."
        ),
    )
    max_evidence_items: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Cantidad máxima de evidencias en modo compacto.",
    )


@router.post("")
def search(request: SearchRequest) -> dict[str, Any]:
    try:
        response = route_query(
            query=request.query,
            limit=request.limit,
        )

        if request.debug:
            return jsonable_encoder(response)

        compact_response = compact_search_response(
            response=response,
            max_evidence_items=request.max_evidence_items,
        )

        return jsonable_encoder(compact_response)

    except Exception as exc:
        return {
            "status": "error",
            "error_type": type(exc).__name__,
            "message": str(exc),
            "traceback": traceback.format_exc(),
        }