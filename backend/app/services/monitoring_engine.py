import ipaddress
import logging
import socket
import time
import uuid
from urllib.parse import urljoin, urlparse

import httpx
import httpcore

from sqlalchemy.orm import Session

from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult

from app.services.incident_service import process_incident
from app.services.alert_service import evaluate_alert_rules
from app.services.audit_service import record_audit


logger = logging.getLogger(__name__)


RETRY_DELAYS = [2, 4, 8, 8]


class PublicOnlyNetworkBackend(httpcore.SyncBackend):
    """Resolve once, reject any non-public answer, and connect to a checked IP."""

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options=None,
    ):
        try:
            addresses = socket.getaddrinfo(
                host,
                port,
                type=socket.SOCK_STREAM,
            )
        except socket.gaierror as exc:
            raise httpcore.ConnectError("Monitor hostname could not be resolved") from exc

        if not addresses:
            raise httpcore.ConnectError("Monitor hostname could not be resolved")

        resolved_ips = []
        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])
            if not ip.is_global or ip.is_multicast:
                raise httpcore.ConnectError(
                    "Monitor URL targets a restricted or private network"
                )
            resolved_ips.append(str(ip))

        last_error = None
        for resolved_ip in dict.fromkeys(resolved_ips):
            try:
                return super().connect_tcp(
                    host=resolved_ip,
                    port=port,
                    timeout=timeout,
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except OSError as exc:
                last_error = exc

        raise httpcore.ConnectError("Unable to connect to a validated public address") from last_error


class PublicOnlyHTTPTransport(httpx.HTTPTransport):
    def __init__(self):
        # Do not honor HTTP_PROXY/HTTPS_PROXY: proxying would bypass the
        # destination-IP validation performed by the network backend.
        super().__init__(trust_env=False)
        self._pool._network_backend = PublicOnlyNetworkBackend()


# ========================================
# GET MONITORING HISTORY
# ========================================

def get_monitor_history(
    db: Session,
    monitor_id: str,
    limit: int = 20
):

    return (
        db.query(MonitoringResult)
        .filter(
            MonitoringResult.monitor_id == monitor_id
        )
        .order_by(
            MonitoringResult.checked_at.desc()
        )
        .limit(limit)
        .all()
    )


# ========================================
# PERFORM HTTP REQUEST
# ========================================

def perform_request(
    url: str,
    timeout_seconds: int = 10,
    max_retries: int = 3
):
    last_error = None
    last_status_code = None
    last_response_time_ms = 0.0

    try:
        validate_public_url(url)
    except ValueError as exc:
        return {
            "status_code": None,
            "response_time_ms": 0.0,
            "is_success": False,
            "error_message": str(exc)
        }

    for attempt in range(1, max_retries + 1):
        attempt_start = time.perf_counter()
        current_url = url

        try:
            with httpx.Client(
                timeout=timeout_seconds,
                follow_redirects=False,
                trust_env=False,
                transport=PublicOnlyHTTPTransport(),
            ) as client:
                for redirect_count in range(6):
                    validate_public_url(current_url)
                    response = client.get(current_url)
                    last_status_code = response.status_code
                    last_response_time_ms = (
                        time.perf_counter() - attempt_start
                    ) * 1000

                    if response.is_redirect and response.headers.get("location"):
                        current_url = urljoin(current_url, response.headers["location"])
                        continue

                    if 200 <= response.status_code < 400:
                        return {
                            "status_code": response.status_code,
                            "response_time_ms": last_response_time_ms,
                            "is_success": True,
                            "error_message": None
                        }

                    if 400 <= response.status_code < 500:
                        return {
                            "status_code": response.status_code,
                            "response_time_ms": last_response_time_ms,
                            "is_success": False,
                            "error_message": f"HTTP request failed with status {response.status_code}"
                        }

                    last_error = f"Server returned HTTP {response.status_code}"
                    break

                else:
                    last_error = "Too many redirects"

        except ValueError as exc:
            last_error = str(exc)
            break

        except httpx.TimeoutException:
            last_response_time_ms = (
                time.perf_counter() - attempt_start
            ) * 1000
            last_error = f"Request timed out after {timeout_seconds} seconds"

        except httpx.RequestError as exc:
            last_response_time_ms = (
                time.perf_counter() - attempt_start
            ) * 1000
            last_error = str(exc)

        except Exception:
            logger.exception("Unexpected monitoring error")
            last_error = "Unexpected monitoring error"
            break

        if attempt < max_retries:
            delay = RETRY_DELAYS[min(attempt - 1, len(RETRY_DELAYS) - 1)]
            logger.info("Retrying request in %s seconds", delay)
            time.sleep(delay)

    return {
        "status_code": last_status_code,
        "response_time_ms": last_response_time_ms,
        "is_success": False,
        "error_message": f"Monitoring failed after {max_retries} attempts: {last_error}"
    }


# ========================================
# RUN MONITOR CHECK
# ========================================

def run_monitor_check(
    db: Session,
    monitor_id: str
):

    monitor = (
        db.query(Monitor)
        .filter(
            Monitor.id == monitor_id
        )
        .first()
    )

    if not monitor:

        logger.warning(
            "Monitor %s not found",
            monitor_id
        )

        return None

    # MONITOR-SPECIFIC SETTINGS
    result_data = perform_request(
        url=monitor.url,
        timeout_seconds=monitor.timeout_seconds,
        max_retries=monitor.max_retries
    )

    monitoring_result = MonitoringResult(
        id=str(uuid.uuid4()),

        monitor_id=monitor.id,

        status_code=result_data["status_code"],

        response_time_ms=result_data["response_time_ms"],

        is_success=result_data["is_success"],

        error_message=result_data["error_message"]
    )

    monitor.status = (
        "up"
        if monitoring_result.is_success
        else "down"
    )

    incident = None

    try:

        # SAVE MONITORING RESULT
        db.add(monitoring_result)

        # PROCESS INCIDENT
        incident, event_type = process_incident(
            db,
            monitor,
            monitoring_result
        )

        if event_type in ("incident_created", "incident_resolved") and incident:
            record_audit(
                db,
                actor=None,
                action=event_type,
                resource_type="incident",
                resource_id=incident.id,
                details={"monitor_id": monitor.id, "source": "monitoring_engine"},
            )

        # EVALUATE ALERT RULES
        # Alert notifications are queued by alert_service.
        evaluate_alert_rules(
            db,
            monitor,
            monitoring_result
        )

        # COMMIT ALL DATABASE CHANGES
        db.commit()

        db.refresh(monitoring_result)

        if incident:
            db.refresh(incident)

    except Exception:

        db.rollback()

        logger.exception(
            "Failed to save monitoring result, incident "
            "or alert event"
        )

        raise

    logger.info(
        "Monitor %s completed with status %s",
        monitor.id,
        monitor.status
    )

    return monitoring_result


# ========================================
# VALIDATE URL
# ========================================

def validate_public_url(url: str) -> str:
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS monitor URLs are allowed")

    if not parsed.hostname:
        raise ValueError("Monitor URL must include a valid hostname")

    if parsed.username or parsed.password:
        raise ValueError("Monitor URLs must not contain credentials")

    hostname = parsed.hostname

    try:
        addresses = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError("Monitor hostname could not be resolved") from exc

    if not addresses:
        raise ValueError("Monitor hostname could not be resolved")

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        # ``is_global`` is available for both IPv4Address and IPv6Address and
        # rejects non-public ranges, while multicast is explicitly blocked
        # because some IPv6 multicast addresses report as global. This also
        # avoids relying on IPv6-only ``is_site_local``.
        if not ip.is_global or ip.is_multicast:
            raise ValueError("Monitor URL targets a restricted or private network")

    return url