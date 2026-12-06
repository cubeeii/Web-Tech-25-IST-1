"""Request timing middleware."""

import logging
from time import perf_counter

from starlette.middleware.base import RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("booknest.requests")


async def request_timing_middleware(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    """Log each request method, path, status, and elapsed milliseconds."""

    started = perf_counter()
    response = await call_next(request)
    elapsed_ms = (perf_counter() - started) * 1000
    logger.info(
        "%s %s -> %s (%.2f ms)",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    return response
