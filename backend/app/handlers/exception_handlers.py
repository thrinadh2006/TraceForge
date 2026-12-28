import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError

from fastapi.responses import JSONResponse

from starlette.exceptions import HTTPException as StarletteHTTPException

from sqlalchemy.exc import SQLAlchemyError, IntegrityError


logger = logging.getLogger(__name__)


def get_request_id(request: Request):

    return getattr(
        request.state,
        "request_id",
        None
    )


# HTTP exception handler
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException
):

    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={
            "error": {
                "code": "HTTP_ERROR",
                "message": str(exc.detail),
                "request_id": get_request_id(request)
            }
        }
    )


# Validation exception handler
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):

    errors = []

    for error in exc.errors():

        errors.append({
            "field": ".".join(
                str(item) for item in error["loc"]
            ),
            "message": error["msg"],
            "type": error["type"]
        })

    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "details": errors,
                "request_id": get_request_id(request)
            }
        }
    )


# Database integrity exception handler
async def integrity_exception_handler(
    request: Request,
    exc: IntegrityError
):

    logger.exception(
        "Database integrity error | Request ID: %s",
        get_request_id(request)
    )

    return JSONResponse(
        status_code=409,
        content={
            "error": {
                "code": "DATABASE_CONFLICT",
                "message": "A database constraint was violated",
                "request_id": get_request_id(request)
            }
        }
    )


# General database exception handler
async def database_exception_handler(
    request: Request,
    exc: SQLAlchemyError
):

    logger.exception(
        "Database operation failed | Request ID: %s",
        get_request_id(request)
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "DATABASE_ERROR",
                "message": "A database operation failed",
                "request_id": get_request_id(request)
            }
        }
    )


# General unexpected exception handler
async def general_exception_handler(
    request: Request,
    exc: Exception
):

    logger.exception(
        "Unexpected application error | Request ID: %s",
        get_request_id(request)
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected server error occurred",
                "request_id": get_request_id(request)
            }
        }
    )