import streamlit as st
from fake_data import QUESTIONS

st.set_page_config(page_title="Q&A", layout="wide")

st.html(
    """
    <style>
        div[data-testid="stExpander"] details {
            background-color: #FFFFFF;
            border: none;
        }

        div[data-testid="stExpander"] summary p {
            font-size: 17px;
            font-weight: 600;
        }

        div[data-testid="stExpander"] summary span[data-testid="stIconMaterial"] {
            color: #397BC4;
        }
        </style>
    """
)

st.caption("RESEARCH / Q&A")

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
        Q&A Board
    </h1>
    """,
    unsafe_allow_html=True,
)

st.write("Ask questions and share knowledge with lab members.")

# Lab discussions

with st.container(border=True):
    st.subheader("Lab discussions", anchor=False)

    if QUESTIONS:
        for question in QUESTIONS:
            answer = question.get("Answer")

            with st.container(border=True):
                question_col, status_col = st.columns(
                    [5, 1],
                    vertical_alignment="center",
                )

                with question_col:
                    with st.expander(
                        f"**{question['Question']}**",
                        icon=":material/chat_bubble_outline:",
                    ):
                        st.divider()
                        st.caption("Answer")

                        if answer:
                            st.write(answer)
                        else:
                            st.caption("No answer yet.")

                with status_col:
                    if answer:
                        st.markdown(":green-badge[Answered]")
                    else:
                        st.markdown(":orange-badge[Unanswered]")
    else:
        st.info("No questions yet. Be the first to ask!")

# Post a new question
with st.container(border=True):
    st.subheader("Post a New Question", anchor=False)

    with st.form("question_form", border=False):
        new_question = st.text_area(
            "Your question",
            placeholder="What would you like to ask?",
            height=120,
        )

        submitted = st.form_submit_button(
            "Post Question",
            type="primary",
            icon=":material/send:",
        )

        if submitted:
            if new_question.strip():
                st.success("Question submitted! (Demo only)")
            else:
                st.warning("Please enter your question.")
