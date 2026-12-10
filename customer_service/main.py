from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .errors import AppError
from .routers.chat import router as chat_router
from .routers.health import router as health_router
from .routers.memories import router as memories_router
from .routers.models import router as models_router
from .routers.rag import router as rag_router
from .routers.sessions import router as sessions_router
from .routers.tools import router as tools_router

app = FastAPI(title="Travel Customer Service", version="0.1.0")
app.include_router(health_router)
app.include_router(sessions_router)
app.include_router(models_router)
app.include_router(memories_router)
app.include_router(tools_router)
app.include_router(rag_router)
app.include_router(chat_router)


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "errorCode": exc.error_code},
    )


@app.exception_handler(RequestValidationError)
async def handle_request_validation(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"detail": "参数校验失败", "errorCode": "VALIDATION_ERROR"},
    )


@app.exception_handler(ValueError)
async def handle_value_error(_: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc), "errorCode": "VALIDATION_ERROR"},
    )
