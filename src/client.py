import json
import logging
from typing import Any, Dict, Optional
import allure
import requests
from src.helpers import operation_id_from_href

log = logging.getLogger(__name__)


class DiskClient:
    def __init__(self, base_url: str, token: str, timeout: int = 15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"OAuth {token}",
        })

    def _attach_debug(self, name: str, content: str):
        # Добавляем технические детали в отчет Allure
        allure.attach(content, name=name, attachment_type=allure.attachment_type.TEXT)

    def _request(
            self,
            method: str,
            path: str,
            params: Optional[Dict[str, Any]] = None,
            json_body: Optional[Dict[str, Any]] = None,
            expected_status: Optional[int] = None,
    ) -> requests.Response:
        url = f"{self.base_url}{path}"

        # --- Человекочитаемое логирование действий ---
        action_map = {
            ("PUT", "/v1/disk/resources"): f"Создаю папку по пути: {params.get('path') if params else '?'}",
            ("GET", "/v1/disk/resources"): f"Проверяю ресурс: {params.get('path') if params else '?'}",
            ("POST",
             "/v1/disk/resources/copy"): f"Копирую ресурс из {params.get('from') if params else '?'} в {params.get('path') if params else '?'}",
            ("DELETE", "/v1/disk/resources"): f"Удаляю ресурс по пути: {params.get('path') if params else '?'}",
            ("GET", "/v1/disk"): "Запрашиваю общую информацию о состоянии Диска",
        }

        # Определяем описание действия
        action_desc = action_map.get((method, path), f"Выполняю запрос {method} на {path}")
        if "/v1/disk/operations/" in path:
            action_desc = f"Проверяю статус выполнения операции: {path.split('/')[-1]}"

        log.info(f">>> ДЕЙСТВИЕ: {action_desc}")

        # Отправка самого запроса
        resp = self.session.request(
            method=method,
            url=url,
            params=params,
            json=json_body,
            timeout=self.timeout,
        )

        # Логируем результат
        if resp.status_code in (200, 201, 202, 204):
            log.info(f"<<< РЕЗУЛЬТАТ: Успешно (Код {resp.status_code})")
        else:
            log.warning(f"<<< РЕЗУЛЬТАТ: Проблема! Код {resp.status_code}, Сообщение: {resp.text}")

        # Технический лог для Allure (чтобы видеть детали под капотом)
        self._attach_debug("response_body", f"Status: {resp.status_code}\n{resp.text}")

        if expected_status is not None:
            assert resp.status_code == expected_status, (
                f"Ошибка: ожидал код {expected_status}, но сервер вернул {resp.status_code}. Ответ: {resp.text}"
            )

        return resp

    # ---------- Методы API ----------

    @allure.step("Запрос информации о Диске")
    def disk_info(self) -> Dict[str, Any]:
        resp = self._request("GET", "/v1/disk", expected_status=200)
        return resp.json()

    @allure.step("Создание папки")
    def create_folder(self, path: str) -> requests.Response:
        return self._request("PUT", "/v1/disk/resources", params={"path": path})

    @allure.step("Получение мета-информации")
    def get_meta(self, path: str) -> requests.Response:
        return self._request("GET", "/v1/disk/resources", params={"path": path})

    @allure.step("Копирование ресурса")
    def copy(self, from_path: str, to_path: str, overwrite: bool = True) -> requests.Response:
        params = {"from": from_path, "path": to_path, "overwrite": str(overwrite).lower()}
        return self._request("POST", "/v1/disk/resources/copy", params=params)

    @allure.step("Проверка статуса операции")
    def operation_status(self, operation_id: str) -> Dict[str, Any]:
        resp = self._request("GET", f"/v1/disk/operations/{operation_id}", expected_status=200)
        return resp.json()

    @allure.step("Удаление ресурса")
    def delete(self, path: str, permanently: bool = True) -> requests.Response:
        params = {"path": path, "permanently": str(permanently).lower()}
        return self._request("DELETE", "/v1/disk/resources", params=params)

    def extract_operation_id(self, resp: requests.Response) -> Optional[str]:
        """
        Извлекает ID операции из ответа сервера, если она выполняется асинхронно.
        """
        try:
            data = resp.json()
            href = data.get("href")
            if href and "/v1/disk/operations/" in href:
                return operation_id_from_href(href)
        except Exception:
            pass
        return None
