"""Streamlit chat interface for the Group 48 cold-chain coordinator."""
from pathlib import Path
from uuid import uuid4

import streamlit as st

from coldchain import ColdChainCoordinator


st.set_page_config(page_title="Group 48 Cold-Chain Coordinator")

PROJECT_DIR = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_DIR / "data" / "streamlit-demo.sqlite3"


@st.cache_resource
def get_coordinator() -> ColdChainCoordinator:
    return ColdChainCoordinator(DATABASE_PATH)


st.title("Group 48 Cold-Chain Coordinator")
st.caption(
    "Phase I demonstration. Temperature limits are synthetic classroom values, "
    "not food-safety standards. Any release is simulated."
)

with st.sidebar:
    st.subheader("Try these requests")
    st.code(
        "create batch B-101 product demo yogurt min 0 max 10\n"
        "temperature is 12 C\n"
        "show batch B-101",
        language="text",
    )
    st.caption("You can also record a disposition or type `help` for examples.")

if "coldchain_session_id" not in st.session_state:
    st.session_state.coldchain_session_id = f"streamlit-{uuid4().hex}"

if "coldchain_messages" not in st.session_state:
    st.session_state.coldchain_messages = [
        {
            "role": "assistant",
            "content": "Hello. I can create batches, record temperatures, show batch status, "
            "record a disposition, and simulate a release.",
        }
    ]

for message in st.session_state.coldchain_messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Enter a batch or temperature request")
if prompt:
    st.session_state.coldchain_messages.append({"role": "user", "content": prompt})
    response = get_coordinator().respond(st.session_state.coldchain_session_id, prompt)
    st.session_state.coldchain_messages.append({"role": "assistant", "content": response})
    st.rerun()
