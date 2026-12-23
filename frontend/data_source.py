"""Загрузка событий и расчёт метрик дашборда.

Это единственное место с расчётами. Страницы (app.py) только отображают результат.

Источник сейчас — CSV (data/events.csv). Когда появится API, заменить нужно
только load_events(). Остальные функции принимают DataFrame и от источника не зависят.

Формат строки повторяет таблицу events из базы данных (database/models.py):
session_id, timestamp, app, window_title, state, duration.

Предположения, которые пока не подтверждены:
- duration измеряется в секундах. В базе это Integer по умолчанию 1, единица не описана.
  Вопрос агенту.
- Допустимые значения state неизвестны. Сейчас только "idle" считается простоем,
  всё остальное считается активным временем. Вопрос агенту.
- Определения должны совпадать с analytics/calculator.py. Этот файл не проверен.
"""

from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).parent / "data" / "events.csv"

IDLE = "idle"
REQUIRED_COLUMNS = ["session_id", "timestamp", "app", "window_title", "state", "duration"]
# window_title в базе nullable, поэтому в список непустых колонок не входит.
NON_EMPTY_COLUMNS = ["session_id", "timestamp", "app", "state", "duration"]


def load_events() -> pd.DataFrame:
    """Читает события из CSV и проверяет их перед расчётами.

    Проверки:
    - все обязательные колонки на месте;
    - в NON_EMPTY_COLUMNS нет пустых значений;
    - duration — число и не отрицательное.

    Исключения:
    - FileNotFoundError, если файла data/events.csv нет;
    - ValueError с описанием, если данные не прошли проверки.

    Тихо считать с пропусками нельзя. Результат отсортирован по session_id и timestamp,
    это нужно для подсчёта переключений.
    """
    df = pd.read_csv(DATA_FILE, parse_dates=["timestamp"])

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"В файле событий нет колонок: {', '.join(missing)}")

    empty = [c for c in NON_EMPTY_COLUMNS if df[c].isna().any()]
    if empty:
        raise ValueError(f"В файле событий есть пустые значения в колонках: {', '.join(empty)}")

    if not pd.api.types.is_numeric_dtype(df["duration"]):
        raise ValueError("Колонка duration должна содержать числа (секунды)")

    if (df["duration"] < 0).any():
        raise ValueError("Колонка duration содержит отрицательные значения")

    return df.sort_values(["session_id", "timestamp"]).reset_index(drop=True)


def active_minutes(df: pd.DataFrame) -> float:
    """Активное время в минутах: сумма duration по событиям, у которых state не idle.

    duration учитывается в секундах (см. предположения в начале модуля).
    """
    return df.loc[df["state"] != IDLE, "duration"].sum() / 60


def idle_minutes(df: pd.DataFrame) -> float:
    """Время простоя в минутах: сумма duration по событиям с state == "idle"."""
    return df.loc[df["state"] == IDLE, "duration"].sum() / 60


def count_switches(df: pd.DataFrame) -> int:
    """Число переключений между приложениями.

    Учитываются только не-idle события. Простой не сбрасывает предыдущее приложение.
    Переключение — смена app между соседними не-idle событиями внутри одной сессии.
    """
    focus = df[df["state"] != IDLE]
    prev_app = focus.groupby("session_id")["app"].shift()
    return int(((focus["app"] != prev_app) & prev_app.notna()).sum())


def compute_metrics(df: pd.DataFrame) -> dict:
    """Считает метрики по всем переданным событиям.

    Фильтрация по дате делается до вызова, в этой функции её нет.

    Возвращает словарь:
    - active_min — активное время, минуты;
    - idle_min — простой, минуты;
    - idle_ratio — доля простоя от общего времени, от 0 до 1;
    - switches — число переключений;
    - by_app — DataFrame с колонкой «минуты», отсортирован по убыванию.
    """
    active = active_minutes(df)
    idle = idle_minutes(df)
    total = active + idle
    by_app = (
        df[df["state"] != IDLE].groupby("app")["duration"].sum() / 60
    ).sort_values(ascending=False)
    return {
        "active_min": active,
        "idle_min": idle,
        "idle_ratio": idle / total if total > 0 else 0.0,
        "switches": count_switches(df),
        "by_app": by_app.to_frame("минуты"),
    }