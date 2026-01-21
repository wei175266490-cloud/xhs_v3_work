from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api_server.routes.health import router as health_router
from api_server.routes.clients import router as clients_router
from api_server.routes.clients_excel import router as clients_excel_router
from api_server.routes.notes import router as notes_router
from api_server.routes.settings import router as settings_router
from api_server.routes.generate import router as generate_router
from api_server.routes.export import router as export_router
from api_server.routes.client_assets import router as client_assets_router
from api_server.routes.client_note_materials import router as client_note_materials_router

def create_app() -> FastAPI:
    app = FastAPI(title="XHS Note Tool API", version="0.1.0")

    @app.get("/")
    def root():
        return {"status": "ok", "docs": "/docs", "health": "/api/health"}

    # CORS: allow local dev frontends
    origins = os.getenv("XHS_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in origins if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ✅ 统一都挂在 /api 下（前端用的就是 /api）
    app.include_router(health_router, prefix="/api")
    app.include_router(clients_router, prefix="/api")
    app.include_router(clients_excel_router, prefix="/api")  # ✅ 关键：放这里
    app.include_router(notes_router, prefix="/api")
    app.include_router(settings_router, prefix="/api")
    app.include_router(generate_router, prefix="/api")
    app.include_router(export_router, prefix="/api")
    # 在 create_app() 里加：
    app.include_router(client_assets_router, prefix="/api")
    app.include_router(client_note_materials_router, prefix="/api")
    # app.include_router(client_assets_router, prefix="/api")

    return app


app = create_app()
