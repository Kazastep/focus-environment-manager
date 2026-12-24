"""Главная страница дашборда.

Здесь только отображение: все расчёты находятся в data_source.py.
Запуск из папки проекта: python -m streamlit run frontend/app.py
"""

from datetime import datetime

import pandas as pd
import streamlit as st

from api_client import ApiError, list_sessions, start_session, stop_session
from data_source import compute_metrics, load_events
from session_logic import find_active_session_id, sessions_table

USER_ID = 1
NO_ACTIVE_MSG = "Активная сессия не найдена"
LOCAL_TZ = datetime.now().astimezone().tzinfo

st.set_page_config(page_title="Focus Dashboard", layout="wide")
st.title("Focus Environment Manager")

if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = None


def sync_active_session():
    try:
        sessions = list_sessions()
    except ApiError as exc:
        st.session_state.flash = ("error", str(exc))
        return
    st.session_state.active_session_id = find_active_session_id(sessions)


def start():
    name = st.session_state.get("session_name", "").strip() or None
    try:
        session = start_session(USER_ID, name)
    except ApiError as exc:
        st.session_state.flash = ("error", str(exc))
        return
    st.session_state.active_session_id = session["session_id"]
    st.session_state.flash = ("success", f"Сессия №{session['session_id']} запущена")


def stop():
    session_id = st.session_state.active_session_id
    try:
        stop_session(session_id)
    except ApiError as exc:
        if exc.status_code == 404:
            st.session_state.active_session_id = None
        st.session_state.flash = ("error", str(exc))
        return
    st.session_state.active_session_id = None
    st.session_state.flash = ("success", "Сессия завершена")


def render_sessions_tab():
    st.caption("Сессии из API, новые сверху.")
    try:
        sessions = list_sessions()
    except ApiError as exc:
        st.error(str(exc))
        return
    if not sessions:
        st.info("Сессий пока нет.")
        return
    st.dataframe(sessions_table(sessions, LOCAL_TZ), hide_index=True)


if not st.session_state.get("synced"):
    sync_active_session()
    st.session_state.synced = True

flash = st.session_state.pop("flash", None)
if flash:
    kind, text = flash
    getattr(st, kind)(text)

active_id = st.session_state.active_session_id

with st.container(border=True):
    st.subheader("Текущая сессия")
    if active_id is None:
        st.info("Нет активной сессии")
    else:
        st.success(f"Активна: сессия №{active_id}")
    st.text_input("Название сессии", key="session_name", disabled=active_id is not None)
    col_start, col_stop = st.columns(2)
    col_start.button("Старт", on_click=start, disabled=active_id is not None)
    col_stop.button("Стоп", on_click=stop, disabled=active_id is None)

try:
    df = load_events()
except (FileNotFoundError, ValueError) as exc:
    st.error(f"Не удалось загрузить события: {exc}")
    df = pd.DataFrame()

m = None
if df.empty:
    st.warning("Нет собранных данных для метрик.")
else:
    m = compute_metrics(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Активное время, мин", f"{m['active_min']:.0f}")
    c2.metric("Простой, мин", f"{m['idle_min']:.0f}")
    c3.metric("Доля простоя", f"{m['idle_ratio']:.0%}")
    c4.metric("Переключения", m["switches"])

tab_sessions, tab_apps, tab_history, tab_future = st.tabs(
    ["Сессии", "По приложениям", "История событий", "Прогноз и концентрация"]
)

with tab_sessions:
    render_sessions_tab()

with tab_apps:
    if m is None:
        st.info("Нет данных для отображения.")
    else:
        st.bar_chart(m["by_app"])

with tab_history:
    if df.empty:
        st.info("Нет событий.")
    else:
        st.dataframe(df)

with tab_future:
    st.info("В разработке: нужны определения и данные от команды.")