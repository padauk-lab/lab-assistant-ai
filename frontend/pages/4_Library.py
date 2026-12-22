import streamlit as st
from fake_data import LIBRARY

st.set_page_config(page_title="Library", layout="wide")

st.caption("RESEARCH / LIBRARY")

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
        Lab Library
    </h1>
    """
)

st.write("Explore research papers, books and learning resources.")

with st.container(border=True):
    st.subheader("Research resources", anchor=False)

    if LIBRARY:
        for item in LIBRARY:
            with st.container(border=True):
                icon_col, info_col, link_col = st.columns(
                    [0.6, 5, 1.5],
                    vertical_alignment="center",
                )

                with icon_col:
                    if "Paper" in item["Title"]:
                        icon = "description"
                    else:
                        icon = "menu_book"

                    st.html(
                        f"""
                        <div style="
                            background: #E8EFF8;
                            border-radius: 12px;
                            width: 54px;
                            height: 54px;
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            color: #397BC4;
                        ">
                            <span style="
                                font-family: 'Material Symbols Rounded';
                                font-size: 30px;
                            ">{icon}</span>
                        </div>
                        """
                    )

                with info_col:
                    st.markdown(f"**{item['Title']}**")
                    st.caption(f"Author: {item['Author']}")

                    tags = " ".join(f":blue-badge[{tag}]" for tag in item["Tags"])
                    st.markdown(tags)

                with link_col:
                    st.link_button(
                        "Open Resource",
                        item["Link"],
                        icon=":material/open_in_new:",
                    )
    else:
        st.info("No research resources available yet.")
