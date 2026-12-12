"""Solver Twin endpoints.

GET /twin/{handle}                        -> {handle, skills, weakest, recommended, ...}
GET /twin/{handle}/predict/{problem_id}   -> {p_solve}
GET /twin/{handle}/genome                 -> Bug Genome: recurring mistake patterns
"""
from fastapi import APIRouter, HTTPException

from . import cf_client, service

router = APIRouter(prefix="/twin", tags=["twin"])


def _check_handle(handle: str) -> None:
    if not cf_client.HANDLE_RE.match(handle):
        raise HTTPException(status_code=400, detail="That doesn't look like a Codeforces handle.")


def _twin_errors(handle: str, e: Exception) -> HTTPException:
    if isinstance(e, cf_client.HandleNotFound):
        return HTTPException(status_code=404, detail=f"No Codeforces user named '{handle}'. Check the spelling.")
    return HTTPException(
        status_code=503,
        detail="Codeforces can't be reached right now and this handle isn't cached yet. Try again in a minute.",
    )


@router.get("/{handle}")
def get_twin(handle: str) -> dict:
    _check_handle(handle)
    try:
        return service.twin_payload(handle)
    except cf_client.CFError as e:
        raise _twin_errors(handle, e) from e


@router.get("/{handle}/predict/{problem_id}")
def predict(handle: str, problem_id: str) -> dict:
    _check_handle(handle)
    try:
        return {"p_solve": service.predict(handle, problem_id)}
    except cf_client.CFError as e:
        raise _twin_errors(handle, e) from e
    except service.ProblemNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("/{handle}/genome")
def get_genome(handle: str) -> dict:
    _check_handle(handle)
    try:
        return service.genome_payload(handle)
    except cf_client.CFError as e:
        raise _twin_errors(handle, e) from e
