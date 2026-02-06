import os

def get_token() -> str:
    token = os.getenv("YANDEX_DISK_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "YANDEX_DISK_TOKEN is not set. "
            "Create .env from .env.example or set env var YANDEX_DISK_TOKEN."
        )
    return token
