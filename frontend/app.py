"""Frontend entry point. Pages call the backend API only, never the database."""

import os
from urllib.request import urlopen

import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Lab Assistant", page_icon="🧪")
st.title("Lab Assistant")
st.caption(f"Backend: {API_URL}")
st.write("Welcome to the IoMT Lab Assistant!")

try:
    with urlopen(f"{API_URL}/health", timeout=3) as response:
        if response.status == 200:
            st.success("Backend: online")
        else:
            st.error("Backend: offline")
except OSError:
    st.error("Backend: offline")