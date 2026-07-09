from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.config import get_settings
from app.routers import detect, sentences, translate, history, emergency, websocket, voice_to_sign
from app.services.client import (
    vision_client, recognition_client, llm_client, tts_client, translation_client,
)
from app.schemas import HealthResponse, ServiceHealth

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Real-time Sign Language Sentence Translator API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"

app.include_router(detect.router, prefix=API_PREFIX)
app.include_router(sentences.router, prefix=API_PREFIX)
app.include_router(translate.router, prefix=API_PREFIX)
app.include_router(history.router, prefix=API_PREFIX)
app.include_router(emergency.router, prefix=API_PREFIX)
app.include_router(websocket.router, prefix=API_PREFIX)
app.include_router(voice_to_sign.router, prefix=API_PREFIX)

if settings.prometheus_enabled:
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    services = ServiceHealth(
        vision=await vision_client.health(),
        recognition=await recognition_client.health(),
        llm=await llm_client.health(),
        tts=await tts_client.health(),
        translation=await translation_client.health(),
        database="up",
    )

    all_up = all(v == "up" for v in services.model_dump().values())
    return HealthResponse(
        status="healthy" if all_up else "degraded",
        version=settings.version,
        services=services,
    )


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.version,
        "docs": "/docs",
    }
