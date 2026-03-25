from fastapi import Header, HTTPException

from app.config import settings


async def verify_api_key(x_api_key: str = Header(alias="X-API-Key", default=None)) -> None:
    """FastAPI 依赖项：校验 X-API-Key 请求头。认证失败统一返回 401，不暴露具体原因。"""
    if not x_api_key or x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Unauthorized")
