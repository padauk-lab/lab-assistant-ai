import streamlit as st
from fake_data import STUDENTS

st.set_page_config(page_title="Progress", layout="wide")

st.caption("RESEARCH / PROGRESS")
st.html(
    """
    <h1 style="
        font-size: 48px;
        font-weight: 700;
        letter-spacing: -1.5px;
        line-height: 1.15;
        color: #14243A;
        margin: 0 0 16px 0;
        padding: 0;
    ">
        Student Progress
    </h1>
    """
)
st.write("Track research projects and development stages.")

stage_colors = {
    "Research": "blue",
    "Development": "violet",
    "Testing": "green",
}

with st.container(border=True):
    st.subheader("Research projects")

    header = st.columns([2, 2, 1.5, 1.5])

    header[0].markdown("**Name**")
    header[1].markdown("**Topic**")
    header[2].markdown("**Stage**")
    header[3].markdown("**Last Update**")

    st.markdown(
        "<hr style='margin: 8px 0 12px 0;'>",
        unsafe_allow_html=True,
    )

    for student in STUDENTS:
        col1, col2, col3, col4 = st.columns([2, 2, 1.5, 1.5])

        stage = student["Stage"]
        color = stage_colors.get(stage, "gray")

        col1.write(student["Name"])
        col2.write(student["Topic"])
        col3.markdown(f":{color}-badge[{stage}]")
        col4.write(student["Last Update"])
