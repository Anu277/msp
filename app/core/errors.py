import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import UJSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


async def http_exception_handler(_, exc: StarletteHTTPException) -> UJSONResponse:
    """
    Handles StarletteHTTPException, translating it into flat dict error data:
        * code - unique code of the error in the system
        * detail - general description of the error
        * fields - list of dicts with description of the error in each field

    :param _:
    :param exc: StarletteHTTPException instance
    :return: UJSONResponse with newly formatted error data
    """
    message = getattr(exc, "detail", "Validation error")
    if message and not any(
        [message.endswith("."), message.endswith("?"), message.endswith("!")]
    ):
        message = message + "."
    data = {
        "errorCodes": [getattr(exc, "error_code", exc.status_code)],
        "description": getattr(exc, "description", None),
        "phrase": getattr(exc, "phrase", None),
        "message": message,
        "fields": getattr(exc, "fields", []),
    }
    return UJSONResponse(
        data, status_code=exc.status_code, headers=getattr(exc, "headers", None)
    )


async def validation_exception_handler(_, exc: RequestValidationError) -> UJSONResponse:
    """
    Handles ValidationError, translating it into flat dict error data:
        * code - unique code of the error in the system
        * detail - general description of the error
        * fields - list of dicts with description of the error in each field

    :param _:
    :param exc: StarletteHTTPException instance
    :return: UJSONResponse with newly formatted error data
    """
    errors = exc.errors()
    fields = []
    for error in errors:
        loc = error["loc"]
        str_loc = []
        for l in loc:
            str_loc.append(str(l))

        field_error = ".".join(str_loc)
        fields.append(field_error)

    message = f"Validation error, missing fields."
    error_codes = [400]

    data = {
        "errorCodes": error_codes,
        "description": getattr(exc, "type", None),
        "phrase": getattr(exc, "msg", None),
        "message": message,
        "fields": fields,
    }
    return UJSONResponse(
        data, status_code=error_codes[0], headers=getattr(exc, "headers", None)
    )


async def not_found_error_handler(_, exc: RequestValidationError) -> UJSONResponse:
    logging.info(f"RequestValidationError: {exc.__dict__}")
    return generic_error_handler(_, exc)


async def internal_server_error_handler(
    _, exc: RequestValidationError
) -> UJSONResponse:
    logging.error(f"RequestValidationError: {exc.__dict__}")
    return generic_error_handler(_, exc)


def generic_error_handler(_, exc: Exception) -> UJSONResponse:
    data = {
        "errorCodes": [getattr(exc, "error_code", 404)],
        "description": getattr(exc, "description", None),
        "phrase": getattr(exc, "phrase", None),
        "message": getattr(exc, "detail", "Not found"),
        "fields": getattr(exc, "fields", []),
    }
    return UJSONResponse(
        data,
        status_code=getattr(exc, "status_code", 404),
        headers=getattr(exc, "headers", None),
    )
