"""运行入口：python -m app.main"""
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import accounts, carts, items
from app.api.config import DATABASE
from app.api.docs import install_openapi
from app.api.errors import APIError, error_response
from app.db import initialize_schema


@asynccontextmanager
async def lifespan(app):
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    initialize_schema(DATABASE)
    yield


app = FastAPI(title="外卖点餐与配送系统", version="common-v1", lifespan=lifespan)
app.add_exception_handler(APIError, error_response)


@app.exception_handler(sqlite3.OperationalError)
async def storage_error(request, exc):
    return await error_response(request, APIError("NOT_READY"))


app.include_router(accounts.router)
app.include_router(items.router)
app.include_router(carts.router)
install_openapi(app)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
