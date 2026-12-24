"""Загрузка данных и расчёт метрик дашборда.

Единственное место с логикой: страницы (app.py) только показывают результат.
Сейчас данные читаются из CSV. Чтобы перейти на API, замените только load_events().

Формат строки совпадает с таблицей events (database/queries.py):
session_id, timestamp, app, window_title, state, duration.
duration — в секундах (предположение, уточнить у агента).

Определения совпадают с analytics/calculator.py:
- активное время — всё, что не имеет state == "idle";
- переключение — смена app между соседними не-idle событиями внутри одной сессии.
"""

from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).parent / "data" / "events.csv"

IDLE = "idle"
REQUIRED_COLUMNS = ["session_id", "timestamp", "app", "window_title", "state", "duration"]
NON_EMPTY_COLUMNS = ["session_id", "timestamp", "app", "state", "duration"]

SESSION_LABELS = {
    "session_id": "Сессия",
    "started_at": "Начало",
    "last_event_at": "Последнее событие",
    "events": "Событий",
    "active_min": "Активно, мин",
}


def load_events() -> pd.DataFrame:
    """Читает события из CSV и проверяет их перед расчётами.

    Проверки:
    - все колонки таблицы events на месте;
    - в ключевых колонках нет пустых значений;
    - duration — число.

    Любая ошибка даёт ValueError с описанием. Тихо считать с пропусками нельзя.
    Сортировка по сессии и времени нужна для подсчёта переключений.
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

    return df.sort_values(["session_id", "timestamp"]).reset_index(drop=True)


def active_minutes(df: pd.DataFrame) -> float:
    """Активное время в минутах: всё, что не idle. duration хранится в секундах."""
    return df.loc[df["state"] != IDLE, "duration"].sum() / 60


def idle_minutes(df: pd.DataFrame) -> float:
    """Время простоя в минутах: события с state == "idle"."""
    return df.loc[df["state"] == IDLE, "duration"].sum() / 60


def count_switches(df: pd.DataFrame) -> int:
    """Число переключений между приложениями, как в calculator.py.

    Учитываются только не-idle события. Простой не сбрасывает предыдущее приложение.
    Переключение — смена app внутри одной сессии.
    """
    focus = df[df["state"] != IDLE]
    prev_app = focus.groupby("session_id")["app"].shift()
    return int(((focus["app"] != prev_app) & prev_app.notna()).sum())


def compute_metrics(df: pd.DataFrame) -> dict:
    """Метрики за день: активное время, простой, доля простоя, переключения, время по приложениям."""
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


def session_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Таблица сессий: начало, последнее событие, число событий, активное время."""
    if df.empty:
        return pd.DataFrame(columns=list(SESSION_LABELS.values()))
    g = df.groupby("session_id")
    out = pd.DataFrame({
        "started_at": g["timestamp"].min(),
        "last_event_at": g["timestamp"].max(),
        "events": g.size(),
    })
    active = df[df["state"] != IDLE].groupby("session_id")["duration"].sum() / 60
    out["active_min"] = active.reindex(out.index).fillna(0).round(1)
    return out.reset_index().rename(columns=SESSION_LABELS)