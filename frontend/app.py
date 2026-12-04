import streamlit as st

from data_source import compute_metrics, load_events, session_summary

st.set_page_config(page_title="Focus Dashboard", layout="wide")
st.title("Focus Environment Manager")
st.caption("Данные: заглушка (CSV). Подключение к API — следующий этап.")

df = load_events()
m = compute_metrics(df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Активное время, мин", f"{m['active_min']:.0f}")
c2.metric("Простой, мин", f"{m['idle_min']:.0f}")
c3.metric("Доля простоя", f"{m['idle_ratio']:.0%}")
c4.metric("Переключения", m["switches"])

tab_sessions, tab_apps, tab_history, tab_future = st.tabs(
    ["Сессии", "По приложениям", "История", "Прогноз и концентрация"]
)

with tab_sessions:
    st.caption("Запуск и остановка сессий из дашборда появятся после подключения API.")
    st.dataframe(session_summary(df))

with tab_apps:
    st.bar_chart(m["by_app"])

with tab_history:
    st.dataframe(df)

with tab_future:
    st.info("В разработке: нужны определения и данные от команды.")