from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from fake_data import EQUIPMENT

st.set_page_config(page_title="Equipment", layout="wide")

st.caption("RESEARCH / EQUIPMENT")

hero_left, hero_right = st.columns(
    [1, 1.5],
    vertical_alignment="center",
)

with hero_left:
    st.markdown(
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
        Lab Equipment
    </h1>
    """,
        unsafe_allow_html=True,
    )
    st.write("Browse and check the availability of lab equipment.")

with hero_right:
    lab_path = Path(__file__).resolve().parents[1] / "assets" / "interactive_lab.html"

    components.html(
        lab_path.read_text(encoding="utf-8"),
        height=180,
        scrolling=False,
    )

search = st.text_input(
    "Search equipment",
    placeholder="Search by equipment name...",
)

filtered_equipment = [item for item in EQUIPMENT if search.lower() in item["Name"].lower()]

with st.container(border=True):
    st.subheader("Equipment inventory", anchor=False)

    if filtered_equipment:
        header = st.columns([2, 1, 1.5, 1.5])

        header[0].markdown("**Name**")
        header[1].markdown("**Quantity**")
        header[2].markdown("**Location**")
        header[3].markdown("**Status**")

        st.markdown(
            "<hr style='margin: 8px 0 12px 0;'>",
            unsafe_allow_html=True,
        )

        for item in filtered_equipment:
            col1, col2, col3, col4 = st.columns([2, 1, 1.5, 1.5])

            col1.write(item["Name"])
            col2.write(item["Quantity"])
            col3.write(item["Location"])

            status = item["Status"]

            if status == "Available":
                col4.markdown(":green-badge[Available]")
            else:
                col4.markdown(":red-badge[Unavailable]")

    else:
        st.info("No equipment found. Try another name.")
