import streamlit as st
from fake_data import LIBRARY

st.set_page_config(page_title="Library", layout="wide")

st.title("Lab Library")

for item in LIBRARY:
    st.subheader(item["Title"])
    st.write(f"Author: {item['Author']}")
    st.write(f"Tags: {', '.join(item['Tags'])}")
    st.link_button("Open Resource", item["Link"])
    st.divider()
