from pathlib import Path
import tempfile
import streamlit as st
from dotenv import load_dotenv

from src.ingest import extract_pdfs_with_metadata
from src.vectorstore import get_collection, index_records

load_dotenv()

st.set_page_config(page_title="AI StudyMate — Week 1", layout="wide")
st.title("AI StudyMate (Week 1: Setup + PDF Upload)")

uploaded_files = st.file_uploader(
    "Upload one or more PDFs", type=["pdf"], accept_multiple_files=True
)

if uploaded_files and st.button("Extract & Index to ChromaDB"):
    temp_paths = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for f in uploaded_files:
            out_path = Path(tmpdir) / f.name
            out_path.write_bytes(f.getbuffer())
            temp_paths.append(out_path)

        records = extract_pdfs_with_metadata(temp_paths)
        collection = get_collection()
        count = index_records(collection, records)

    st.success(f"Indexed {count} page chunks across {len(uploaded_files)} PDF(s).")
