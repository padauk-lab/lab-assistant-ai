import streamlit as st

from fake_data import EQUIPMENT

st.set_page_config(page_title="Equipment", layout="wide")

st.title("Lab Equipment")

search = st.text_input("Search equipment")

filtered_equipment = [
    item
    for item in EQUIPMENT
    if search.lower() in item["Name"].lower()
]

if filtered_equipment:
    st.dataframe(filtered_equipment, hide_index=True)
else:
    st.info("No equipment found.")