from datetime import tzinfo

import pandas as pd

COLUMNS = ["Название", "Начало", "Конец", "Статус"]


def find_active_session_id(sessions: list[dict]) -> int | None:
    active = [s for s in sessions if s["ended_at"] is None]
    return active[-1]["session_id"] if active else None


def sessions_table(sessions: list[dict], local_tz: tzinfo) -> pd.DataFrame:
    if not sessions:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.DataFrame(sessions)
    df["started_at"] = pd.to_datetime(df["started_at"], utc=True).dt.tz_convert(local_tz)
    df["ended_at"] = pd.to_datetime(df["ended_at"], utc=True).dt.tz_convert(local_tz)
    df["Статус"] = df["ended_at"].isna().map(lambda active: "активна" if active else "завершена")
    df["name"] = df["name"].fillna("—")
    df = df.sort_values("started_at", ascending=False)
    df = df.rename(columns={"name": "Название", "started_at": "Начало", "ended_at": "Конец"})
    return df[COLUMNS].reset_index(drop=True)