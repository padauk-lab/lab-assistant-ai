import streamlit as st
from fake_data import STUDENTS

st.set_page_config(page_title="Progress", layout="wide")

st.title("Student Progress")

st.dataframe(STUDENTS, hide_index=True)
