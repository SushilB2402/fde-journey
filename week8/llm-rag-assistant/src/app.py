"""Streamlit page for the FastAPI docs assistant.

Run from the project folder:  streamlit run src/app.py
The API key is read from the ANTHROPIC_API_KEY environment variable. Never put it in a file.
"""
import os

import streamlit as st

from answer import AnswerError, answer_question
from config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION,
    MAX_DISTANCE,
    MODEL_ANSWER,
    REFUSAL,
    TOP_K,
)
from retrieve import search

st.set_page_config(page_title="FastAPI docs assistant", layout="wide")


@st.cache_resource(show_spinner="Loading the embedding model and index...")
def warm_up():
    """Load the embedding model and open Chroma once, not on every click."""
    search("warm up", k=1)
    return True


warm_up()

with st.sidebar:
    st.header("Settings")
    st.write(f"Model: `{MODEL_ANSWER}`")
    st.write(f"Collection: `{COLLECTION}`")
    st.write(f"Chunk size: {CHUNK_SIZE} (overlap {CHUNK_OVERLAP})")
    st.write(f"Max distance: {MAX_DISTANCE}")
    k = st.slider("Chunks retrieved (k)", min_value=1, max_value=8, value=TOP_K)
    show_chunks = st.toggle("Show retrieved chunks (debug)", value=False)

st.title("FastAPI docs assistant")
st.caption("Answers come only from the FastAPI documentation, with the sources listed below each answer.")

if not os.environ.get("ANTHROPIC_API_KEY"):
    st.error(
        "ANTHROPIC_API_KEY is not set. Create your own key in the Anthropic Console and set it as an "
        "environment variable, then restart the app. See the README."
    )
    st.stop()

# One API call per submit. The form stops Streamlit calling the model on every widget change.
with st.form("ask"):
    question = st.text_input("Ask a question about FastAPI")
    submitted = st.form_submit_button("Ask", type="primary")

if submitted:
    if not question.strip():
        st.warning("Type a question first.")
    else:
        with st.spinner("Searching the docs and writing an answer..."):
            try:
                st.session_state["result"] = answer_question(question.strip(), k=k)
            except AnswerError as exc:
                st.session_state.pop("result", None)
                st.error(str(exc))

# The result lives in session_state so toggling the debug switch does not call the model again.
result = st.session_state.get("result")
if result:
    st.subheader(result["question"])
    if result["refused"]:
        st.info(REFUSAL)
        why = "no chunk was close enough" if result["reason"].startswith("no chunk") else "the model found no answer in the chunks"
        closest = result["closest_distance"]
        st.caption(f"Declined because {why}. Closest chunk distance: {closest:.3f}." if closest is not None else f"Declined because {why}.")
    else:
        st.markdown(result["answer"])
        for w in result["warnings"]:
            st.warning(w)

    if result["citations"]:
        st.markdown("### Sources")
        for c in result["citations"]:
            chunk = result["chunks"][c["n"] - 1]
            title = f"[{c['n']}] {c['source']} - {c['heading']} (distance {c['distance']:.3f})"
            with st.expander(title):
                st.text(chunk["text"][:800])

    if show_chunks:
        st.markdown("### Retrieved chunks sent to the model")
        if not result["chunks"]:
            st.write("None. No chunk was within the distance limit.")
        for i, chunk in enumerate(result["chunks"], start=1):
            with st.expander(f"[{i}] {chunk['source']} - {chunk['heading']} (distance {chunk['distance']:.3f})"):
                st.text(chunk["text"])

    if result["usage"]:
        u = result["usage"]
        st.caption(f"Tokens: {u['input_tokens']} in / {u['output_tokens']} out")
