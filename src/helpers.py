import time
from urllib.parse import urlparse

def operation_id_from_href(href: str) -> str:
    path = urlparse(href).path.rstrip("/")
    return path.split("/")[-1]

def wait_until(predicate, timeout_s: int = 20, interval_s: float = 0.5):
    end = time.time() + timeout_s
    last_exc = None
    while time.time() < end:
        try:
            if predicate():
                return
        except Exception as exc:
            last_exc = exc
        time.sleep(interval_s)
    if last_exc:
        raise TimeoutError(f"Condition not met within {timeout_s}s. Last error: {last_exc}")
    raise TimeoutError(f"Condition not met within {timeout_s}s.")
