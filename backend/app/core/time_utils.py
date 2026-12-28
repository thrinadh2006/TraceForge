from datetime import datetime, timezone


def utc_now_naive() -> datetime:
    """Return current UTC time without tzinfo for existing MySQL DATETIME columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
