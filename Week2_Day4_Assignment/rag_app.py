
import os
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

# Load .env from the same folder as this Python file
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# LangSmith tracing is configured through .env
# No separate tracing code is required.


# ==========================================
# 2. STREAMLIT PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Multi-PDF RAG Assistant",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Multi-PDF RAG Assistant")

st.write(
    "Upload multiple PDF documents, ask questions across "
    "your documents, and receive AI-generated answers "
    "with page-level source references."
)


# ==========================================
# 3. CHECK OPENAI API KEY
# ==========================================

if not OPENAI_API_KEY:
    st.error(
        "OPENAI_API_KEY not found. "
        "Please check your .env file."
    )
    st.stop()


# ==========================================
# 4. INITIALIZE SESSION STATE
# ==========================================

if "store" not in st.session_state:
    st.session_state.store = None

if "indexed_files" not in st.session_state:
    st.session_state.indexed_files = []

if "chunk_count" not in st.session_state:
    st.session_state.chunk_count = 0

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# ==========================================
# 5. INITIALIZE AI COMPONENTS
# ==========================================

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",
    api_key=OPENAI_API_KEY
)

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=OPENAI_API_KEY
)


# ==========================================
# 6. PDF UPLOAD SECTION
# ==========================================

st.divider()

st.subheader("1. Upload PDF Documents")

uploaded_files = st.file_uploader(
    "Choose one or more PDF documents",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:

    st.write("Selected PDF documents:")

    for uploaded_file in uploaded_files:
        st.write(f"📄 {uploaded_file.name}")

    # ======================================
    # 7. BUILD FAISS KNOWLEDGE BASE
    # ======================================

    if st.button("Build Knowledge Base", type="primary"):

        all_chunks = []
        successfully_loaded_files = []

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=150
        )

        progress = st.progress(0)

        try:

            for index, uploaded_file in enumerate(uploaded_files):

                st.write(
                    f"Processing: {uploaded_file.name}"
                )

                # Save uploaded PDF temporarily
                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=".pdf"
                ) as temp_file:

                    temp_file.write(
                        uploaded_file.getvalue()
                    )

                    temp_path = temp_file.name

                try:

                    # Extract PDF content
                    loader = PyPDFLoader(temp_path)

                    documents = loader.load()

                    # Check whether PDF contains extractable text
                    if not documents or not any(
                        doc.page_content.strip()
                        for doc in documents
                    ):

                        st.warning(
                            f"No extractable text found in "
                            f"{uploaded_file.name}. "
                            "It may be a scanned PDF."
                        )

                        continue

                    # Preserve original filename
                    # and page metadata
                    for document in documents:

                        document.metadata["source"] = (
                            uploaded_file.name
                        )

                    # Split PDF content into chunks
                    chunks = splitter.split_documents(
                        documents
                    )

                    if chunks:

                        all_chunks.extend(chunks)

                        successfully_loaded_files.append(
                            uploaded_file.name
                        )

                finally:

                    # Delete temporary PDF
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

                progress.progress(
                    (index + 1) / len(uploaded_files)
                )

            # Check extracted content
            if not all_chunks:

                st.error(
                    "No readable text was found in "
                    "the uploaded PDF documents."
                )

                st.stop()

            # ==================================
            # 8. CREATE FAISS VECTOR DATABASE
            # ==================================

            with st.spinner(
                "Creating embeddings and FAISS vector database..."
            ):

                vector_store = FAISS.from_documents(
                    documents=all_chunks,
                    embedding=embeddings
                )

                # Store vector database in session state
                st.session_state.store = vector_store

                st.session_state.chunk_count = len(
                    all_chunks
                )

                st.session_state.indexed_files = (
                    successfully_loaded_files
                )

                # Clear old conversation after re-indexing
                st.session_state.chat_history = []

            st.success(
                f"Successfully indexed "
                f"{len(all_chunks)} text chunks "
                f"from {len(successfully_loaded_files)} PDF documents!"
            )

        except Exception as error:

            st.error(
                f"Knowledge base creation failed: {error}"
            )


# ==========================================
# 9. KNOWLEDGE BASE STATUS
# ==========================================

if st.session_state.store is not None:

    st.divider()

    st.subheader("2. Knowledge Base Status")

    col1, col2 = st.columns(2)

    col1.metric(
        "PDF Documents Indexed",
        len(st.session_state.indexed_files)
    )

    col2.metric(
        "Total Text Chunks",
        st.session_state.chunk_count
    )

    st.write("Indexed documents:")

    for filename in st.session_state.indexed_files:

        st.write(f"📄 {filename}")

    # Reset knowledge base
    if st.button("Clear Knowledge Base"):

        st.session_state.store = None
        st.session_state.indexed_files = []
        st.session_state.chunk_count = 0
        st.session_state.chat_history = []

        st.rerun()


# ==========================================
# 10. QUESTION AND ANSWER SECTION
# ==========================================

if st.session_state.store is not None:

    st.divider()

    st.subheader("3. Ask Questions Across Your PDFs")

    question = st.text_input(
        "Enter your question",
        placeholder=(
            "Example: What are the main components "
            "of platform architecture?"
        )
    )

    if st.button("Get Answer", type="primary"):

        if not question.strip():

            st.warning(
                "Please enter a question."
            )

        else:

            try:

                with st.spinner(
                    "Searching documents and generating answer..."
                ):

                    # Retrieve relevant PDF chunks
                    retriever = (
                        st.session_state.store.as_retriever(
                            search_kwargs={"k": 6}
                        )
                    )

                    relevant_docs = retriever.invoke(
                        question
                    )

                    if not relevant_docs:

                        st.warning(
                            "No relevant information was found "
                            "in the uploaded documents."
                        )

                    else:

                        # ==================================
                        # 11. PREPARE DOCUMENT CONTEXT
                        # ==================================

                        context_parts = []

                        for doc in relevant_docs:

                            filename = doc.metadata.get(
                                "source",
                                "Unknown document"
                            )

                            page_number = (
                                doc.metadata.get("page", 0) + 1
                            )

                            context_parts.append(
                                f"Source: {filename}\n"
                                f"Page: {page_number}\n"
                                f"Content: {doc.page_content}"
                            )

                        context = "\n\n".join(
                            context_parts
                        )

                        # ==================================
                        # 12. GENERATE AI ANSWER
                        # ==================================

                        prompt = f"""
You are an intelligent Multi-PDF
document question-answering assistant.

Answer the user's question using ONLY
the information provided in the document context.

Follow these instructions:

1. Give a clear, accurate and structured answer.

2. Do not invent information that is not
   available in the documents.

3. If the answer is not available in the
   documents, clearly say so.

4. If two documents contain conflicting
   information, explain the disagreement
   and identify the relevant sources.

5. Support your answer using the available
   document information.

6. Do not claim that you checked the entire
   document when only retrieved sections
   are available in the context.

DOCUMENT CONTEXT:

{context}

USER QUESTION:

{question}

ANSWER:
"""

                        response = llm.invoke(
                            prompt
                        )

                        # ==================================
                        # 13. DISPLAY ANSWER
                        # ==================================

                        st.subheader("AI Generated Answer")

                        st.write(
                            response.content
                        )

                        # ==================================
                        # 14. DISPLAY SOURCE REFERENCES
                        # ==================================

                        st.subheader("Document Sources")

                        seen_sources = set()

                        for doc in relevant_docs:

                            filename = doc.metadata.get(
                                "source",
                                "Unknown document"
                            )

                            page_number = (
                                doc.metadata.get("page", 0) + 1
                            )

                            source_key = (
                                filename,
                                page_number
                            )

                            if source_key not in seen_sources:

                                st.caption(
                                    f"📄 {filename} "
                                    f"— Page {page_number}"
                                )

                                seen_sources.add(
                                    source_key
                                )

                        # Store conversation history
                        st.session_state.chat_history.append(
                            {
                                "question": question,
                                "answer": response.content
                            }
                        )

            except Exception as error:

                st.error(
                    f"Question answering failed: {error}"
                )


# ==========================================
# 15. APPLICATION FOOTER
# ==========================================

st.divider()

st.caption(
    "Multi-PDF RAG Assistant | "
    "Powered by LangChain, OpenAI, FAISS and Streamlit"
)
