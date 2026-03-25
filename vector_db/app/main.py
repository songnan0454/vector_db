import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── 启动时初始化元数据索引 ────────────────────────────────────────
    from app.repositories.opensearch_repo import OpenSearchRepository

    try:
        repo = OpenSearchRepository()
        await asyncio.to_thread(repo.ensure_meta_index)
        logger.info("OpenSearch meta index initialized.")
    except Exception as exc:
        logger.warning("Failed to initialize meta index on startup: %s", exc)
    yield


app = FastAPI(
    title="Vector DB API",
    version="1.0.0",
    description="基于 OpenSearch 的向量数据库 RAG 服务",
    lifespan=lifespan,
)


# ── 统一异常处理 ──────────────────────────────────────────────────────

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"code": 400, "message": "参数错误", "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception: %s", exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "内部服务器错误"},
    )


# ── 注册路由 ──────────────────────────────────────────────────────────

from app.api import documents, knowledge_bases, search  # noqa: E402

app.include_router(knowledge_bases.router)
app.include_router(documents.router)
app.include_router(search.router)


# ── 健康检查 ──────────────────────────────────────────────────────────

@app.get("/health", tags=["health"])
async def health_check():
    from app.repositories.opensearch_repo import OpenSearchRepository

    services: dict = {
        "api": "ok",
        "opensearch": "unknown",
    }

    try:
        repo = OpenSearchRepository()
        ok = await asyncio.to_thread(repo.check_connection)
        services["opensearch"] = "ok" if ok else "error"
    except Exception:
        services["opensearch"] = "error"

    overall = "ok" if services["opensearch"] == "ok" else "degraded"
    return {"code": 200, "message": "health check", "data": {"status": overall, "services": services}}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.app_host, port=settings.app_port)
