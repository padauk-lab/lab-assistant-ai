from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Chat", layout="wide")

st.caption("RESEARCH / AI CHAT")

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
        Lab Assistant Chat
    </h1>
    """
)

st.write("Your intelligent companion for research and discovery.")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []


# Process a question
def send_message(prompt):
    st.session_state.messages.append({"role": "user", "content": prompt})

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": "Chat coming soon",
        }
    )


# Welcome screen
if not st.session_state.messages:
    particle_path = Path(__file__).resolve().parents[1] / "assets" / "particle_text.html"

    components.html(
        particle_path.read_text(encoding="utf-8"),
        height=220,
        scrolling=False,
    )

    st.html(
        """
        <div style="text-align:center;">
            <h2 style="
                color:#14243A;
                font-size:28px;
                margin:0 0 12px 0;
            ">
                How can I help you today?
            </h2>

            <p style="
                color:#64748B;
                font-size:15px;
                margin-bottom:28px;
            ">
                Ask about your research, equipment
                or learning resources.
            </p>
        </div>
        """
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        with st.container(border=True):
            st.markdown(":blue[:material/science:] **Research**")

            st.button(
                "How do I start an IoT project?",
                key="example_research",
                use_container_width=True,
                on_click=send_message,
                args=("How do I start an IoT project?",),
            )

    with col2:
        with st.container(border=True):
            st.markdown(":blue[:material/memory:] **Equipment**")

            st.button(
                "What equipment is available?",
                key="example_equipment",
                use_container_width=True,
                on_click=send_message,
                args=("What equipment is available?",),
            )

    with col3:
        with st.container(border=True):
            st.markdown(":blue[:material/menu_book:] **Library**")

            st.button(
                "Where can I find AI resources?",
                key="example_library",
                use_container_width=True,
                on_click=send_message,
                args=("Where can I find AI resources?",),
            )


# Chat screen
else:
    for message in st.session_state.messages:
        avatar = ":material/smart_toy:" if message["role"] == "assistant" else ":material/person:"

        with st.chat_message(
            message["role"],
            avatar=avatar,
        ):
            st.write(message["content"])


# Chat input
if prompt := st.chat_input("Ask anything about your research..."):
    if prompt.strip():
        send_message(prompt.strip())
        st.rerun()
