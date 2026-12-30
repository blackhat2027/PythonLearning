
import os
import json
import re
import streamlit as st

from pathlib import Path
from dotenv import load_dotenv

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

DATA_FILE = BASE_DIR / "schemes_detailed.json"

st.set_page_config(
    page_title="Tamil Nadu Agriculture Schemes AI",
    page_icon="🌾",
    layout="wide"
)


# --------------------------------------------------
# 2. PAGE DESIGN
# --------------------------------------------------

st.title("🌾 Tamil Nadu Agriculture Schemes AI Assistant")

st.write(
    "Ask questions about Tamil Nadu government agriculture "
    "schemes, subsidies, eligibility and required documents."
)

st.divider()


# --------------------------------------------------
# 3. CHECK API KEY
# --------------------------------------------------

if not OPENAI_API_KEY:
    st.error(
        "OPENAI_API_KEY was not found. "
        "Please configure your .env file."
    )
    st.stop()


# --------------------------------------------------
# 4. LOAD JSON DATA
# --------------------------------------------------

@st.cache_data
def load_scheme_data(file_path):

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


if not DATA_FILE.exists():
    st.error("schemes_detailed.json was not found.")
    st.stop()

try:
    scheme_data = load_scheme_data(str(DATA_FILE))
except Exception as error:
    st.error(f"Unable to load JSON data: {error}")
    st.stop()


# --------------------------------------------------
# 5. CONVERT JSON RECORDS INTO DOCUMENTS
# --------------------------------------------------

def clean_text(value):

    if not value:
        return ""

    value = re.sub(r"<[^>]+>", " ", str(value))
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def create_documents(data):

    documents = []

    for scheme in data:

        for detail in scheme.get("details", []):

            raw = detail.get("raw_response", {})

            content = f"""
Department: {scheme.get('department', '')}

Scheme Name: {detail.get('scheme_name', '')}

Input Type: {detail.get('input_type_name', '')}

Component: {detail.get('class_name', '')}

Subsidy:
{clean_text(raw.get('pattern_of_subsidy', ''))}

Scheme Description:
{clean_text(raw.get('scheme_desc', ''))}

Eligibility:
{clean_text(raw.get('eligibility', ''))}

Required Documents:
{clean_text(raw.get('doc_req', ''))}

Additional Details:
{clean_text(detail.get('details_text', ''))}
"""

            metadata = {
                "scheme_id": str(detail.get("scheme_id", "")),
                "scheme_name": clean_text(
                    detail.get("scheme_name", "")
                ),
                "input_type_id": str(
                    detail.get("input_type_id", "")
                ),
                "input_type_name": clean_text(
                    detail.get("input_type_name", "")
                ),
                "class_id": str(detail.get("class_id", "")),
                "component": clean_text(
                    detail.get("class_name", "")
                ),
                "source_url": detail.get("source_url", "")
            }

            documents.append(
                Document(
                    page_content=content.strip(),
                    metadata=metadata
                )
            )

    return documents


documents = create_documents(scheme_data)


# --------------------------------------------------
# 6. INITIALIZE SESSION STATE
# --------------------------------------------------

if "vector_store" not in st.session_state:
    st.session_state.vector_store = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# --------------------------------------------------
# 7. CREATE VECTOR DATABASE
# --------------------------------------------------

st.sidebar.header("Knowledge Base")

st.sidebar.metric(
    "Agriculture Schemes",
    len(scheme_data)
)

st.sidebar.metric(
    "Component Records",
    len(documents)
)

if st.sidebar.button(
    "Build / Rebuild Knowledge Base",
    use_container_width=True
):

    with st.spinner("Creating embeddings and indexing schemes..."):

        try:

            embeddings = OpenAIEmbeddings(
                model="text-embedding-3-small",
                api_key=OPENAI_API_KEY
            )

            vector_store = FAISS.from_documents(
                documents,
                embeddings
            )

            st.session_state.vector_store = vector_store

            st.sidebar.success(
                f"Successfully indexed {len(documents)} records!"
            )

        except Exception as error:

            st.sidebar.error(
                f"Knowledge base creation failed: {error}"
            )


# --------------------------------------------------
# 8. CHAT INTERFACE
# --------------------------------------------------

st.subheader("Ask Your Agriculture Question")

question = st.text_input(
    "Enter your question",
    placeholder="Example: What subsidy is available for green manure seeds?"
)

if st.button("Get Answer", type="primary"):

    if not question.strip():

        st.warning("Please enter a question.")

    elif st.session_state.vector_store is None:

        st.warning(
            "Please build the knowledge base first "
            "using the button in the sidebar."
        )

    else:

        with st.spinner("Searching agriculture schemes..."):

            try:

                # Retrieve relevant records
                retriever = st.session_state.vector_store.as_retriever(
                    search_kwargs={"k": 5}
                )

                relevant_docs = retriever.invoke(question)

                # Prepare context
                context_parts = []

                for index, doc in enumerate(relevant_docs, 1):

                    context_parts.append(
                        f"""
SOURCE {index}

Scheme: {doc.metadata.get('scheme_name', '')}

Component: {doc.metadata.get('component', '')}

Scheme ID: {doc.metadata.get('scheme_id', '')}

Component ID: {doc.metadata.get('class_id', '')}

Information:
{doc.page_content}
"""
                    )

                context = "\n\n".join(context_parts)

                # Initialize language model
                llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=0,
                    api_key=OPENAI_API_KEY
                )

                prompt = f"""
You are a Tamil Nadu Agriculture Government Schemes AI Assistant.

Answer the user's question using ONLY the information
provided in the retrieved context.

Instructions:

1. Give clear and practical answers.
2. Explain subsidies and financial limits accurately.
3. Mention eligibility and required documents when available.
4. Never invent missing information.
5. If information is unavailable, clearly say so.
6. If retrieved records disagree, explain the disagreement.
7. Support questions in English and Tamil.
8. Preserve the original meaning of Tamil scheme names.
9. Distinguish between different scheme components.
10. Do not assume that every scheme is available in every district.

Retrieved Context:

{context}

User Question:

{question}

Provide a structured and easy-to-understand answer.
"""

                response = llm.invoke(prompt)

                answer = response.content

                st.session_state.chat_history.append({
                    "question": question,
                    "answer": answer,
                    "sources": relevant_docs
                })

            except Exception as error:

                st.error(f"Unable to generate answer: {error}")


# --------------------------------------------------
# 9. DISPLAY CHAT HISTORY AND SOURCES
# --------------------------------------------------

for chat in reversed(st.session_state.chat_history):

    st.markdown("### 🧑 Your Question")
    st.write(chat["question"])

    st.markdown("### 🤖 AI Answer")
    st.markdown(chat["answer"])

    st.markdown("### 📚 Retrieved Sources")

    displayed_sources = set()

    for doc in chat["sources"]:

        metadata = doc.metadata

        source_key = (
            metadata.get("scheme_id"),
            metadata.get("class_id")
        )

        if source_key in displayed_sources:
            continue

        displayed_sources.add(source_key)

        with st.expander(
            f"{metadata.get('scheme_name', 'Scheme')} "
            f"— {metadata.get('component', 'Component')}"
        ):

            st.write(
                f"**Scheme ID:** {metadata.get('scheme_id')}"
            )

            st.write(
                f"**Component ID:** {metadata.get('class_id')}"
            )

            st.write(
                f"**Input Type:** "
                f"{metadata.get('input_type_name')}"
            )

            source_url = metadata.get("source_url")

            if source_url:
                st.markdown(
                    f"[View official source]({source_url})"
                )

            st.write("**Retrieved information:**")
            st.write(doc.page_content)

    st.divider()


# --------------------------------------------------
# 10. CLEAR CHAT
# --------------------------------------------------

if st.sidebar.button("Clear Chat"):

    st.session_state.chat_history = []

    st.rerun()


st.caption(
    "AI-powered agriculture scheme information assistant. "
    "Always verify scheme availability and application details "
    "with the official Tamil Nadu Agriculture Department."
)
