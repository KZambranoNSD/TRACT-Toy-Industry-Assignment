from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import affected_toys, auth, exposure, health, suppliers, toys
from app.config import settings

app = FastAPI(title="TRACT")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors_origin],
    # POST for /auth/login; PUT and DELETE for /suppliers/{id}/flag.
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(toys.router)
app.include_router(suppliers.router)
app.include_router(affected_toys.router)
app.include_router(exposure.router)
