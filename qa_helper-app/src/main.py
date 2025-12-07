import os
from contextlib import asynccontextmanager

import redis.asyncio as redis
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
from fastapi_limiter import FastAPILimiter

from api import router as api_router
from core import settings
from core.db import db_helper


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_url = os.getenv("REDIS_URL", settings.redis.url)
    redis_client = redis.from_url(
        redis_url,
        encoding="utf-8",
        decode_responses=True,
    )

    await FastAPILimiter.init(redis_client)

    try:
        yield
    finally:
        await db_helper.dispose()
        try:
            await redis_client.close()
        except Exception:
            pass


app = FastAPI(
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
)

origins = settings.cors.allowed_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.run.host,
        port=settings.run.port,
        reload=True,
    )
