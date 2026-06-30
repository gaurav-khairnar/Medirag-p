import os
from pathlib import Path
import streamlit as st
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# Paths
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = str(BASE_DIR / "chroma_db_data")
PDF_PATH = Path(os.getenv("MEDISYNC_PDF_PATH", str(BASE_DIR / "The-Gale-Encyclopedia-of-Medicine-3rd-Edition.pdf")))


@st.cache_resource
def load_embedding_model():
    """Loads the embedding model for vectorization."""
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

@st.cache_resource
def get_retriever():
    """
    Initializes or loads the Vector Database (ChromaDB).
    Returns a retriever object used to search the PDF.
    """
    embedding_model = load_embedding_model()
    
    # 1. Check if DB exists
    if os.path.exists(DB_PATH) and os.listdir(DB_PATH):
        # Load existing chroma db
        vectorstore = Chroma(persist_directory=DB_PATH, embedding_function=embedding_model)
        print("Loaded existing Vector Store.")
    else:
        # 2. Create DB if it doesn't exist
        if not PDF_PATH.exists():
            st.warning(f"PDF file not found: {PDF_PATH}. The app will fall back to web search.")
            return None
        with st.spinner("Indexing PDF document (this may take a while)..."):
            # Load the document
            loader = PyMuPDFLoader(str(PDF_PATH))
            pages = loader.load()
            doc = pages[30:-439] if len(pages) > 469 else pages
            # Split the text
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits = text_splitter.split_documents(doc)
            vectorstore = Chroma.from_documents(
                documents=splits,
                embedding=embedding_model,
                persist_directory=DB_PATH
            )
        print("Created new Vector Store.")
    return vectorstore.as_retriever()


