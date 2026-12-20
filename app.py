from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Студенттердің үлгерімі",
    page_icon="🎓",
    layout="wide",
)

st.title("🎓 Студенттердің оқу үлгерімі")
st.caption("Пәндер мен оқу топтары бойынша нәтижелерді талдау")

# CSV файлды жүктеу
uploaded_file = st.file_uploader("CSV файлын жүктеңіз", type=["csv"])
sample_file = Path(__file__).with_name("students.csv")

try:
    df = pd.read_csv(uploaded_file if uploaded_file is not None else sample_file)
except (ValueError, OSError, UnicodeError) as error:
    st.error(f"Файлды оқу мүмкін болмады: {error}")
    st.stop()

if uploaded_file is None:
    st.caption("Қазір үлгілік деректер көрсетілуде. Өз CSV файлыңызды жүктей аласыз.")

# Деректерді тексеру және өңдеу
required_columns = ["student", "group", "subject", "score"]
if not all(col in df.columns for col in required_columns):
    st.error("CSV файлында student, group, subject, score бағандары болуы керек.")
    st.stop()

df["score"] = pd.to_numeric(df["score"], errors="coerce")
for col in ["student", "group", "subject"]:
    df[col] = df[col].astype("string").str.strip().replace("", pd.NA)

df = df.dropna(subset=required_columns)
df = df[df["score"].between(0, 100)].copy()
df = df.drop_duplicates(subset=required_columns)

if df.empty:
    st.error("Жарамды деректер табылмады.")
    st.stop()

# Сүзгілер
st.sidebar.header("Сүзгілер")
groups = sorted(df["group"].unique())
subjects = sorted(df["subject"].unique())

selected_groups = st.sidebar.multiselect("Оқу топтары", groups, default=groups)
selected_subjects = st.sidebar.multiselect("Пәндер", subjects, default=subjects)
score_range = st.sidebar.slider("Балл аралығы", 0, 100, (0, 100))

filtered_df = df[
    df["group"].isin(selected_groups)
    & df["subject"].isin(selected_subjects)
    & df["score"].between(*score_range)
].copy()

if filtered_df.empty:
    st.warning("Таңдалған сүзгілер бойынша деректер жоқ.")
    st.stop()

# 50 балл — жобада қолданылатын шартты өту шегі
filtered_df["status"] = filtered_df["score"].apply(
    lambda score: "Өтті" if score >= 50 else "Өтпеді"
)

# 4 KPI көрсеткіші
col1, col2, col3, col4 = st.columns(4)

col1.metric("Студенттер саны", filtered_df["student"].nunique())
col2.metric("Орташа балл", f'{filtered_df["score"].mean():.1f}')
col3.metric("Ең жоғары балл", f'{filtered_df["score"].max():g}')
col4.metric("Өткен нәтижелер үлесі", f'{(filtered_df["score"] >= 50).mean() * 100:.1f}%')

st.divider()

# 1. Бағандық диаграмма
subject_data = filtered_df.groupby("subject", as_index=False)["score"].mean()

# 2. Дөңгелек диаграмма
status_data = filtered_df["status"].value_counts().rename_axis("status").reset_index(name="count")

left, right = st.columns(2)
with left:
    fig1 = px.bar(
        subject_data, x="subject", y="score", color="subject",
        title="Пәндер бойынша орташа балл",
        labels={"subject": "Пән", "score": "Орташа балл"},
        range_y=[0, 100],
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig1.update_layout(showlegend=False)
    st.plotly_chart(fig1, use_container_width=True)

with right:
    fig2 = px.pie(
        status_data, names="status", values="count",
        title="Нәтижелер (өту шегі: 50 балл)",
        hole=0.4,
        color="status",
        color_discrete_map={"Өтті": "#16a34a", "Өтпеді": "#dc2626"},
    )
    st.plotly_chart(fig2, use_container_width=True)

# 3. Гистограмма
fig3 = px.histogram(
    filtered_df, x="score", nbins=10,
    title="Баллдар бойынша нәтижелердің таралуы",
    labels={"score": "Балл", "count": "Нәтижелер саны"},
    color_discrete_sequence=["#2563eb"],
)
fig3.update_layout(yaxis_title="Нәтижелер саны")
st.plotly_chart(fig3, use_container_width=True)

# Студенттердің рейтингі
ranking = (
    filtered_df.groupby("student", as_index=False)["score"].mean()
    .sort_values("score", ascending=False)
)
ranking["score"] = ranking["score"].round(1)

st.subheader("🏆 Студенттер рейтингі")
st.dataframe(
    ranking.rename(columns={"student": "Студент", "score": "Орташа балл"}),
    hide_index=True,
    use_container_width=True,
)

# Сүзгіден өткен деректер
st.subheader("📋 Деректер кестесі")
st.dataframe(filtered_df, hide_index=True, use_container_width=True)

st.download_button(
    "Талдау нәтижесін CSV форматында жүктеу",
    filtered_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="student_analysis.csv",
    mime="text/csv",
)
