import json
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.routers import auth, chat, companies, uploads, dashboard
from app.routers.dashboard import templates 

logger = logging.getLogger("app")

def create_application() -> FastAPI:
    """
    Application Factory
    """
    application = FastAPI(
        title=settings.PROJECT_NAME,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url="/docs",
        redoc_url=None,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(auth.router, prefix=f"{settings.API_V1_STR}")
    application.include_router(chat.router, prefix=settings.API_V1_STR)
    application.include_router(uploads.router, prefix=settings.API_V1_STR)
    application.include_router(companies.router, prefix=settings.API_V1_STR)
  
    application.include_router(dashboard.router)

    return application

app = create_application()

templates.env.filters["tojson"] = lambda obj: json.dumps(obj, default=str)


@app.on_event("startup")
async def startup_event():
    logger.info(f"Application Startup: {settings.PROJECT_NAME} is Ready.")

@app.get("/", include_in_schema=False)
async def root_redirect():
    """Redirect root path to dashboard"""
    return RedirectResponse(url="/login")

@app.get("/health", tags=["System"])
async def health_check():
    """Lightweight health check for load balancers"""
    return {"status": "ok", "version": "1.0.0"}