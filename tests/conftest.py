import logging.config
import os
from os import path
from datetime import datetime
import random
import string
import pytest
from dotenv import load_dotenv
from src.client import DiskClient
from src.config import get_token
from src.helpers import wait_until

load_dotenv()

_log_file_path = path.join(path.dirname(path.abspath(__file__)), "..", "logging.ini")
if path.exists(_log_file_path):
    logging.config.fileConfig(_log_file_path, disable_existing_loggers=False)

def pytest_addoption(parser):
    parser.addini("base_url", help="Base URL for tests")

def _rand_suffix(n: int = 6) -> str:
    return "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(n))

@pytest.fixture(scope="session")
def base_url(pytestconfig) -> str:
    return pytestconfig.getini("base_url")

@pytest.fixture(scope="session")
def disk_client(base_url) -> DiskClient:
    token = get_token()
    return DiskClient(base_url=base_url, token=token)

@pytest.fixture()
def test_root_folder() -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"/autotest_{ts}_{_rand_suffix()}"

@pytest.fixture()
def ensure_root_folder(disk_client: DiskClient, test_root_folder: str):
    resp = disk_client.create_folder(test_root_folder)
    assert resp.status_code in (201, 409)
    yield test_root_folder
    disk_client.delete(test_root_folder, permanently=True)

def wait_copy_done(disk_client: DiskClient, resp):
    # Если 201 — операция уже выполнена синхронно
    if resp.status_code == 201:
        return

    op_id = disk_client.extract_operation_id(resp)
    if not op_id:
        return

    def _is_done():
        st = disk_client.operation_status(op_id)
        return st.get("status") == "success"

    wait_until(_is_done, timeout_s=30, interval_s=0.7)

@pytest.fixture()
def copy_waiter(disk_client: DiskClient):
    return lambda resp: wait_copy_done(disk_client, resp)
