import sys
import traceback
from pathlib import Path
from typing import Any


# Permite ejecutar el script desde la raíz del proyecto:
# python scripts/smoke_test_search.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.routing.query_router import route_query  # noqa: E402


def _get_nested_value(data: dict[str, Any], path: str) -> Any:
    """
    Obtiene un valor anidado usando rutas tipo:
    - count.video_count
    - count.selected_source
    - route
    """
    current: Any = data

    for part in path.split("."):
        if not isinstance(current, dict):
            return None

        current = current.get(part)

    return current


def _to_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _assert_equal(
    response: dict[str, Any],
    path: str,
    expected: Any,
) -> tuple[bool, str]:
    received = _get_nested_value(response, path)

    if received == expected:
        return True, f"{path} = {expected}"

    return False, f"{path}: esperado={expected!r}, recibido={received!r}"


def _assert_int_equal(
    response: dict[str, Any],
    path: str,
    expected: int,
) -> tuple[bool, str]:
    received = _get_nested_value(response, path)
    received_int = _to_int(received)

    if received_int == expected:
        return True, f"{path} = {expected}"

    return False, f"{path}: esperado={expected!r}, recibido={received!r}"


def _assert_int_gte(
    response: dict[str, Any],
    path: str,
    minimum: int,
) -> tuple[bool, str]:
    received = _get_nested_value(response, path)
    received_int = _to_int(received)

    if received_int is not None and received_int >= minimum:
        return True, f"{path} >= {minimum}"

    return False, f"{path}: esperado >= {minimum}, recibido={received!r}"


def _assert_no_visual_frame_in_results(
    response: dict[str, Any],
) -> tuple[bool, str]:
    results = response.get("results") or []

    for index, result in enumerate(results):
        doc_type = result.get("doc_type")
        source = result.get("source")

        if doc_type == "visual_frame" or source == "visual_frame":
            return (
                False,
                f"results[{index}] contiene visual_frame, pero esta ruta debe ser textual.",
            )

    return True, "results no contiene visual_frame"


def _assert_has_visual_frame_in_strong_results(
    response: dict[str, Any],
) -> tuple[bool, str]:
    strong_results = response.get("strong_results") or []

    for result in strong_results:
        if result.get("doc_type") == "visual_frame":
            return True, "strong_results contiene al menos un visual_frame"

    return False, "strong_results no contiene visual_frame"


def _run_test(
    name: str,
    query: str,
    limit: int,
    assertions: list,
) -> bool:
    print(f"\n=== {name} ===")
    print(f"Query: {query}")

    try:
        response = route_query(
            query=query,
            limit=limit,
        )
    except Exception as exc:
        print("[FAIL] Error ejecutando route_query")
        print(f"Tipo: {type(exc).__name__}")
        print(f"Mensaje: {exc}")
        print(traceback.format_exc())
        return False

    failed_messages: list[str] = []

    for assertion in assertions:
        ok, message = assertion(response)

        if ok:
            print(f"[OK] {message}")
        else:
            print(f"[FAIL] {message}")
            failed_messages.append(message)

    if failed_messages:
        print(f"Resultado: FAIL - {len(failed_messages)} validación(es) fallaron.")
        return False

    print("Resultado: OK")
    return True


def main() -> int:
    tests = [
        {
            "name": "Conteo de Colorado debe usar entidad fuerte",
            "query": "¿En cuántos videos aparece Colorado?",
            "limit": 10,
            "assertions": [
                lambda response: _assert_equal(
                    response,
                    "route",
                    "count_entity_or_text_mentions",
                ),
                lambda response: _assert_equal(
                    response,
                    "count.selected_source",
                    "entity",
                ),
                lambda response: _assert_int_equal(
                    response,
                    "count.video_count",
                    1,
                ),
                lambda response: _assert_equal(
                    response,
                    "count.has_strong_entity",
                    True,
                ),
            ],
        },
        {
            "name": "Conteo de Keiko debe usar texto",
            "query": "¿En cuántos videos aparece Keiko?",
            "limit": 10,
            "assertions": [
                lambda response: _assert_equal(
                    response,
                    "route",
                    "count_entity_or_text_mentions",
                ),
                lambda response: _assert_equal(
                    response,
                    "count.selected_source",
                    "text",
                ),
                lambda response: _assert_int_equal(
                    response,
                    "count.video_count",
                    5,
                ),
                lambda response: _assert_equal(
                    response,
                    "count.has_strong_entity",
                    False,
                ),
            ],
        },
        {
            "name": "Conteo textual exacto de extorsión",
            "query": "¿En cuántos videos se menciona extorsión?",
            "limit": 10,
            "assertions": [
                lambda response: _assert_equal(
                    response,
                    "route",
                    "count_text_mentions",
                ),
                lambda response: _assert_int_equal(
                    response,
                    "count.video_count",
                    5,
                ),
                lambda response: _assert_int_equal(
                    response,
                    "count.segment_count",
                    6,
                ),
            ],
        },
        {
            "name": "Conteo visual de motocicleta",
            "query": "¿En cuántos videos aparece una motocicleta?",
            "limit": 10,
            "assertions": [
                lambda response: _assert_equal(
                    response,
                    "route",
                    "count_visual_mentions",
                ),
                lambda response: _assert_int_equal(
                    response,
                    "count.video_count",
                    5,
                ),
                lambda response: _assert_int_gte(
                    response,
                    "count.frame_count",
                    1,
                ),
            ],
        },
        {
            "name": "Qué se dijo sobre Keiko debe usar contexto textual ampliado",
            "query": "¿Qué se dijo sobre Keiko?",
            "limit": 5,
            "assertions": [
                lambda response: _assert_equal(
                    response,
                    "route",
                    "textual_answer_builder",
                ),
                lambda response: _assert_equal(
                    response,
                    "intent",
                    "textual_search",
                ),
                lambda response: _assert_int_equal(
                    response,
                    "video_count",
                    5,
                ),
                lambda response: _assert_int_equal(
                    response,
                    "result_video_count",
                    5,
                ),
                lambda response: _assert_no_visual_frame_in_results(response),
            ],
        },
        {
            "name": "Motocicleta caída debe usar búsqueda visual/híbrida",
            "query": "¿Dónde aparece una motocicleta caída?",
            "limit": 10,
            "assertions": [
                lambda response: _assert_equal(
                    response,
                    "route",
                    "answer_builder",
                ),
                lambda response: _assert_equal(
                    response,
                    "intent",
                    "general_search",
                ),
                lambda response: _assert_int_gte(
                    response,
                    "strong_video_count",
                    2,
                ),
                lambda response: _assert_has_visual_frame_in_strong_results(response),
            ],
        },
    ]

    passed = 0
    failed = 0

    print("Iniciando smoke test de búsqueda/RAG...")
    print(f"Proyecto: {PROJECT_ROOT}")

    for test in tests:
        ok = _run_test(
            name=test["name"],
            query=test["query"],
            limit=test["limit"],
            assertions=test["assertions"],
        )

        if ok:
            passed += 1
        else:
            failed += 1

    print("\n==============================")
    print("RESUMEN FINAL")
    print("==============================")
    print(f"Pruebas correctas: {passed}")
    print(f"Pruebas fallidas:  {failed}")
    print(f"Total:             {passed + failed}")

    if failed > 0:
        print("\nResultado general: FAIL")
        return 1

    print("\nResultado general: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())