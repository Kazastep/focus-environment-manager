from pathlib import Path

import pandas as pd

# Путь строим от самого файла, чтобы работало из любой папки запуска
DATA_FILE = Path(__file__).parent / "data" / "events.csv"


def load_events() -> pd.DataFrame:
    """Читает события. Позже здесь появится запрос к API, остальной код не меняется."""
    return pd.read_csv(DATA_FILE, parse_dates=["timestamp"])


def compute_metrics(df: pd.DataFrame) -> dict:
    """Считает метрики. Логика повторяет calculator.py."""
    # Длительности в секундах, для показа переводим в минуты
    active = df.loc[df["state"] == "active", "duration"].sum()
    idle = df.loc[df["state"] == "idle", "duration"].sum()
    total = active + idle

    # Переключения: сортируем по сессии и времени, сравниваем app с предыдущей строкой сессии
    df = df.sort_values(["session_id", "timestamp"])
    prev_app = df.groupby("session_id")["app"].shift()
    switches = int(((df["app"] != prev_app) & prev_app.notna()).sum())

    # Время по приложениям: только активные события
    by_app = (
        df[df["state"] == "active"].groupby("app")["duration"].sum() / 60
    ).sort_values(ascending=False)

    return {
        "active_min": active / 60,
        "idle_min": idle / 60,
        "idle_ratio": idle / total if total > 0 else 0.0,
        "switches": switches,
        "by_app": by_app.to_frame("минуты"),
    }
def session_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Сводка по сессиям: начало, последнее событие, число событий и активное время."""
    g = df.groupby("session_id")
    out = pd.DataFrame({
        "начало": g["timestamp"].min(),
        "последнее событие": g["timestamp"].max(),
        "событий": g.size(),
    })
    active = df[df["state"] == "active"].groupby("session_id")["duration"].sum() / 60
    out["активно, мин"] = active.reindex(out.index).fillna(0).round(1)
    return out.reset_index()