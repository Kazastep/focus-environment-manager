"""HTTP-клиент для обращения к FastAPI-бэкенду.

Здесь только сетевые запросы и разбор ответов. Расчётов и отображения нет.
Адрес сервера берётся из переменной окружения API_URL, по умолчанию http://localhost:8000.
"""

import os

import requests

API_URL = os.environ.get("API_URL", "http://localhost:8000")
TIMEOUT = 5


class ApiError(Exception):
    """Ошибка при обращении к API.

    status_code — HTTP-код ответа (404, 409, 500 и т.д.).
    None означает, что сервер не ответил (нет связи или таймаут).
    """

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def _request(method: str, path: str, **kwargs):
    """Отправляет запрос и возвращает разобранный JSON.

    Поднимает ApiError с понятным сообщением, если связи нет,
    сервер не ответил вовремя или вернул ошибку.
    """
    url = f"{API_URL}{path}"
    try:
        response = requests.request(method, url, timeout=TIMEOUT, **kwargs)
    except requests.ConnectionError as exc:
        raise ApiError("Нет связи с сервером") from exc
    except requests.Timeout as exc:
        raise ApiError("Сервер не ответил вовремя") from exc

    if response.ok:
        return response.json()

    detail = None
    try:
        body = response.json()
        if isinstance(body, dict):
            detail = body.get("detail")
    except ValueError:
        pass
    if not isinstance(detail, str):
        detail = "Ошибка запроса к серверу"
    raise ApiError(detail, status_code=response.status_code)


def list_sessions() -> list[dict]:
    """Возвращает список всех сессий пользователя."""
    return _request("GET", "/sessions")


def start_session(user_id: int, name: str | None = None) -> dict:
    """Создаёт новую сессию и возвращает её данные."""
    return _request("POST", "/sessions", json={"user_id": user_id, "name": name})


def stop_session(session_id: int) -> dict:
    """Завершает сессию по id. Бэкенд ответит 404, если активной сессии нет."""
    return _request("POST", f"/sessions/{session_id}/stop")


def rename_session(session_id: int, name: str) -> dict:
    """Меняет название сессии по id."""
    return _request("PUT", f"/sessions/{session_id}", json={"name": name})