"""Guardrail: every non-public route must depend on get_current_finisher_id.

If a new endpoint forgets the Finisher scope, this fails before review does
(specs/2026-12-07-isolation).
"""

from fastapi import APIRouter, FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, iter_route_contexts

from app.auth import CurrentFinisherId, get_current_finisher_id
from app.main import app

# Routes anyone may call. Keep this list short and justify every entry.
PUBLIC_PATHS = {
    "/health",  # Liveness check, no data.
    "/auth/login",  # Has to work before there is a token.
    "/openapi.json",  # FastAPI's generated docs.
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
}


def depends_on(dependant: Dependant, target) -> bool:
    return any(
        sub.call is target or depends_on(sub, target) for sub in dependant.dependencies
    )


def unscoped_routes(application: FastAPI) -> list[str]:
    """Paths outside PUBLIC_PATHS that are not scoped to the caller's Finisher."""
    # iter_route_contexts flattens included routers, giving each route its
    # full path. Dependencies set on include_router(...) are not in
    # original_route.dependant, so such a route is reported: put the scope on
    # each endpoint. The check can over-report, never under-report.
    unscoped = []
    for context in iter_route_contexts(application.routes):
        if context.path in PUBLIC_PATHS:
            continue
        route = context.original_route
        if not isinstance(route, APIRoute) or not depends_on(
            route.dependant, get_current_finisher_id
        ):
            unscoped.append(context.path)
    return unscoped


def test_every_non_public_route_is_scoped_to_the_finisher():
    assert unscoped_routes(app) == []


def test_guardrail_reports_an_unscoped_route():
    probe = FastAPI()

    @probe.get("/scoped")
    def scoped(finisher_id: CurrentFinisherId) -> str:
        return finisher_id

    @probe.get("/leaky")
    def leaky() -> str:
        return "everyone's data"

    router = APIRouter(prefix="/nested")

    @router.get("/leaky")
    def nested_leaky() -> str:
        return "everyone's data"

    probe.include_router(router)

    assert unscoped_routes(probe) == ["/leaky", "/nested/leaky"]
