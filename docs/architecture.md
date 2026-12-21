# AI StudyMate Architecture

```mermaid
flowchart LR
    User[User] -->|Selects PDF files| UI[Streamlit app<br/>app.py]

    subgraph Ingestion["PDF ingestion"]
        UI -->|Uploaded files| Temp[Temporary directory]
        Temp -->|PDF paths| Extract[PyMuPDF extraction<br/>src/ingest.py]
        Extract -->|Non-empty page text| Records[Page records<br/>text + source/page metadata]
    end

    subgraph Indexing["Vector indexing"]
        Records -->|Upsert| Store[src/vectorstore.py]
        Store --> Collection[ChromaDB collection<br/>study_mate_docs]
        Collection -->|Persisted locally| DB[(./chroma_db)]
    end

    Store -->|Indexed page count| UI
    UI -->|Success message| User
```

The app extracts text from each uploaded PDF page, skips blank pages, and
upserts the remaining text and metadata into the persistent ChromaDB collection.
Uploaded files are held in a temporary directory and removed when processing
finishes. The current workflow indexes documents; it does not yet query them or
call the configured Groq or Gemini APIs.
