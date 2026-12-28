import logging
import time

from uuid import uuid4


logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:

    def __init__(self, app):

        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":

            await self.app(scope, receive, send)

            return

        request_id = str(uuid4())

        scope.setdefault("state", {})["request_id"] = request_id

        method = scope.get("method", "UNKNOWN")

        path = scope.get("path", "/")

        start_time = time.perf_counter()

        status_code = 500

        async def send_with_request_id(message):

            nonlocal status_code

            if message["type"] == "http.response.start":

                status_code = message["status"]

                headers = list(message.get("headers", []))

                headers.append(
                    (
                        b"x-request-id",
                        request_id.encode("utf-8")
                    )
                )

                message["headers"] = headers

            await send(message)

        try:

            await self.app(
                scope,
                receive,
                send_with_request_id
            )

        except Exception:

            logger.exception(
                "Unhandled request error | "
                "Request ID: %s | "
                "Method: %s | "
                "Path: %s",
                request_id,
                method,
                path
            )

            raise

        finally:

            duration_ms = round(
                (time.perf_counter() - start_time) * 1000,
                2
            )

            logger.info(
                "Request completed | "
                "Request ID: %s | "
                "Method: %s | "
                "Path: %s | "
                "Status: %s | "
                "Duration: %s ms",
                request_id,
                method,
                path,
                status_code,
                duration_ms
            )