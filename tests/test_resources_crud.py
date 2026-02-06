import allure
from src.helpers import wait_until


@allure.epic("Yandex Disk API")
@allure.feature("Resources CRUD")
def test_resources_put_get_post_copy_delete(disk_client, ensure_root_folder, copy_waiter):
    root = ensure_root_folder
    src_folder = f"{root}/src"
    dst_folder = f"{root}/dst_copy"

    # 1. PUT: Создаем исходную папку
    disk_client.create_folder(src_folder)

    # GET: Явная проверка существования папки перед копированием
    r_meta_src = disk_client.get_meta(src_folder)
    assert r_meta_src.status_code == 200
    assert r_meta_src.json().get("type") == "dir"

    # 2. POST: Копируем папку (может быть асинхронным)
    r_copy = disk_client.copy(from_path=src_folder, to_path=dst_folder, overwrite=True)
    assert r_copy.status_code in (201, 202)

    # Ожидаем завершения операции через Polling (если пришел статус 202)
    copy_waiter(r_copy)

    # Дополнительная проверка: ждем физического появления папки в системе
    def dst_exists():
        r = disk_client.get_meta(dst_folder)
        return r.status_code == 200

    wait_until(dst_exists, timeout_s=15, interval_s=0.5)

    # 3. DELETE: Удаляем созданную копию
    r_del = disk_client.delete(dst_folder, permanently=True)
    assert r_del.status_code in (202, 204)

    # Проверка удаления (ожидаем 404 или 410)
    def dst_deleted():
        r = disk_client.get_meta(dst_folder)
        return r.status_code in (404, 410)

    wait_until(dst_deleted, timeout_s=10, interval_s=0.5)
