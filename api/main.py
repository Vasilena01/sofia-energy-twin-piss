"""FastAPI app entrypoint."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import admin, buildings, export, optimize, scenarios, simulate

app = FastAPI(
    title="Urban Digital Twin — Energy & Solar",
    description=(
        "Цифров двойник за енергийна ефективност и соларен потенциал на сгради. "
        "Предоставя данни за сгради, оценки на годишно потребление и PV добив, "
        "what-if сценарии и бюджетна оптимизация."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(buildings.router)
app.include_router(simulate.router)
app.include_router(optimize.router)
app.include_router(scenarios.router)
app.include_router(export.router)
app.include_router(admin.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "Urban Digital Twin API",
        "docs": "/docs",
        "health": "/health",
    }
