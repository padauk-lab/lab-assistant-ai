import streamlit as st
from fake_data import QUESTIONS

st.set_page_config(page_title="Q&A", layout="wide")

st.title("Q&A Board")

for item in QUESTIONS:
    with st.expander(item["Question"]):
        st.write(item["Answer"])

st.divider()

st.subheader("Post a New Question")

with st.form("question_form"):
    question = st.text_area("Your question")
    submitted = st.form_submit_button("Post Question")

    if submitted:
        if question.strip():
            st.success("Question submitted (demo only).")
        else:
            st.warning("Please enter a question.")
