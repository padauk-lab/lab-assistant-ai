"""Frontend entry point. Pages call the backend API only, never the database."""

import os
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components
from fake_data import EQUIPMENT, QUESTIONS, STUDENTS

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Lab Assistant",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.logo(
    str(Path(__file__).resolve().parent / "assets" / "lab_logo.svg"),
    size="large",
)


def home():
    header, status = st.columns([4, 1])

    with header:
        st.caption("RESEARCH / WORKSPACE")

    with status:
        try:
            response = requests.get(f"{API_URL}/health", timeout=3)
            online = response.status_code == 200
        except requests.RequestException:
            online = False

        if online:
            st.markdown(":green-badge[● Backend online]")
        else:
            st.markdown(":red-badge[● Backend offline]")

    hero_left, hero_right = st.columns(
        [1.2, 1],
        vertical_alignment="center",
    )

    with hero_left:
        st.markdown(
            """
            <div style="color:#1687B8;
                        font-size:13px;
                        letter-spacing:2px;
                        font-weight:500;">
                INTELLIGENCE IN MOTION
            </div>

            <h1 style="font-size:48px;
                       line-height:1.15;
                       letter-spacing:-1.5px;
                       margin:20px 0;
                       padding:0;
                       color:#14243A;">
                Connecting<br>
                curiosity &amp;<br>
                discovery.
            </h1>

            <p style="font-size:16px;
                      color:#64748B;
                      margin-top:20px;">
                Your intelligent research workspace.
            </p>
            """,
            unsafe_allow_html=True,
        )

    with hero_right:
        sphere_path = Path(__file__).resolve().parent / "assets" / "neural_sphere.html"

        components.html(
            sphere_path.read_text(encoding="utf-8"),
            height=320,
            scrolling=False,
        )

    st.divider()
    st.subheader("Lab overview")

    available_equipment = sum(
        item["Quantity"] for item in EQUIPMENT if item["Status"] == "Available"
    )

    open_questions = sum(1 for question in QUESTIONS if not question.get("Answer"))

    col1, col2, col3 = st.columns(3)

    with col1:
        with st.container(border=True):
            st.metric("Students", len(STUDENTS))
            st.caption("Lab members")

    with col2:
        with st.container(border=True):
            st.metric("Equipment available", available_equipment)
            st.caption("Available units")

    with col3:
        with st.container(border=True):
            st.metric("Open questions", open_questions)
            st.caption("Awaiting answers")


pages = [
    st.Page(
        home,
        title="Home",
        icon=":material/home:",
        default=True,
    ),
    st.Page(
        "pages/1_Progress.py",
        title="Progress",
        icon=":material/monitoring:",
    ),
    st.Page(
        "pages/2_Equipment.py",
        title="Equipment",
        icon=":material/memory:",
    ),
    st.Page(
        "pages/3_QA.py",
        title="Q&A",
        icon=":material/forum:",
    ),
    st.Page(
        "pages/4_Library.py",
        title="Library",
        icon=":material/menu_book:",
    ),
    st.Page(
        "pages/5_Chat.py",
        title="AI Chat",
        icon=":material/smart_toy:",
    ),
]

navigation = st.navigation(pages)
navigation.run()
