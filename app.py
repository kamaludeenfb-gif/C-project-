from pathlib import Path
import re
import tempfile

import streamlit as st
from dotenv import load_dotenv

from src.ingest import extract_pdfs_with_metadata
from src.vectorstore import get_collection, index_records

load_dotenv()

QUIZ_QUESTIONS = [
    {
        "question": "Which component in this demo extracts text from PDF pages?",
        "options": ["PyMuPDF", "Streamlit", "ChromaDB"],
        "answer": "PyMuPDF",
    },
    {
        "question": "Where are extracted page records indexed?",
        "options": ["ChromaDB", "A spreadsheet", "A web browser"],
        "answer": "ChromaDB",
    },
    {
        "question": "What should a StudyMate answer cite?",
        "options": ["A source page in the uploaded PDF", "A guessed page", "No source"],
        "answer": "A source page in the uploaded PDF",
    },
]


def find_source_excerpt(question: str, records: list[dict]) -> dict | None:
    terms = set(re.findall(r"\w+", question.lower()))
    terms = {term for term in terms if len(term) > 2}
    if not terms:
        return None

    matches = []
    for record in records:
        text = record["text"]
        words = set(re.findall(r"\w+", text.lower()))
        score = len(terms & words)
        if score:
            matches.append((score, record))
    if not matches:
        return None

    _, record = max(matches, key=lambda match: match[0])
    text = record["text"]
    first_match = min(
        (text.lower().find(term) for term in terms if term in text.lower()),
        default=0,
    )
    start = max(0, first_match - 180)
    excerpt = text[start : start + 600].strip()
    if start:
        excerpt = f"...{excerpt}"
    if start + 600 < len(text):
        excerpt = f"{excerpt}..."
    return {"excerpt": excerpt, "metadata": record["metadata"]}


def make_extract_summary(records: list[dict]) -> str:
    excerpts = []
    for record in records:
        sentences = re.split(r"(?<=[.!?])\s+", record["text"])
        excerpt = " ".join(sentence for sentence in sentences[:2] if sentence)
        if excerpt:
            meta = record["metadata"]
            excerpts.append(f"- **{meta['source']} · page {meta['page']}:** {excerpt}")
        if len(excerpts) == 5:
            break
    return "\n".join(excerpts)


st.set_page_config(page_title="AI StudyMate", page_icon="📚", layout="wide")
st.title("📚 AI StudyMate")
st.caption("Upload your notes, explore their content, and track your study progress.")

for key, default in {
    "study_records": [],
    "study_files": [],
    "chat_history": [],
    "summary_text": "",
    "quiz_attempts": [],
    "latest_quiz": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("Your study material")
    uploaded_files = st.file_uploader(
        "Upload PDF notes",
        type=["pdf"],
        accept_multiple_files=True,
        help="Upload one or more PDFs to prepare page text for this study session.",
    )
    if uploaded_files:
        st.caption("Selected files")
        for uploaded_file in uploaded_files:
            st.write(f"📄 {uploaded_file.name}")

    process_clicked = st.button(
        "Process document",
        type="primary",
        disabled=not uploaded_files,
        use_container_width=True,
    )

    if process_clicked and uploaded_files:
        temp_paths = []
        with st.spinner("Extracting PDF pages and indexing notes..."):
            with tempfile.TemporaryDirectory() as tmpdir:
                for uploaded_file in uploaded_files:
                    safe_name = Path(uploaded_file.name).name
                    output_path = Path(tmpdir) / safe_name
                    output_path.write_bytes(uploaded_file.getbuffer())
                    temp_paths.append(output_path)

                records = extract_pdfs_with_metadata(temp_paths)
                indexed_count = index_records(get_collection(), records)

        st.session_state.study_records = records
        st.session_state.study_files = [f.name for f in uploaded_files]
        st.session_state.chat_history = []
        st.session_state.summary_text = ""
        if records:
            st.success(f"Ready: {indexed_count} page(s) indexed")
        else:
            st.warning("No selectable text was found in the uploaded PDFs.")

    if st.session_state.study_files:
        st.success("Processed")
        for filename in st.session_state.study_files:
            st.caption(f"📄 {filename}")
    else:
        st.info("Upload and process a PDF to get started.")

chat_tab, summary_tab, quiz_tab, progress_tab = st.tabs(
    ["💬 Chat Q&A", "📝 Summary", "✅ Quiz", "📊 Progress"]
)

with chat_tab:
    st.subheader("Ask your notes")
    st.caption(
        "Responses are grounded in matching PDF text. If no supporting passage is "
        "found, StudyMate will say so instead of guessing."
    )

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("source"):
                st.caption(message["source"])

    question = st.chat_input(
        "Ask a question about your uploaded PDF...",
        disabled=not st.session_state.study_records,
    )
    if question:
        st.session_state.chat_history.append(
            {"role": "user", "content": question}
        )
        source = find_source_excerpt(question, st.session_state.study_records)
        if source:
            meta = source["metadata"]
            response = f"**Relevant passage from your notes:**\n\n> {source['excerpt']}"
            citation = f"Source: {meta['source']} · page {meta['page']}"
        else:
            response = (
                "I couldn't find a matching passage in the uploaded PDF, so I "
                "can't answer that from your notes."
            )
            citation = None
        st.session_state.chat_history.append(
            {"role": "assistant", "content": response, "source": citation}
        )
        st.rerun()

    if not st.session_state.study_records:
        st.info("Process a PDF in the sidebar to enable questions.")

with summary_tab:
    st.subheader("Notes summary")
    st.write("Create a quick, extractive overview of the processed PDF pages.")
    if st.button(
        "Generate summary",
        disabled=not st.session_state.study_records,
        key="generate_summary",
    ):
        st.session_state.summary_text = make_extract_summary(
            st.session_state.study_records
        )

    if st.session_state.summary_text:
        st.markdown(st.session_state.summary_text)
        st.caption("Extracted from your PDF pages; no generated claims are added.")
    else:
        st.info("Process a PDF, then generate a summary to see key page excerpts.")

with quiz_tab:
    st.subheader("Knowledge check")
    st.caption("Demo questions for the current prototype; replace with PDF-based questions later.")

    with st.form("sample_quiz"):
        answers = {}
        for index, item in enumerate(QUIZ_QUESTIONS):
            answers[index] = st.radio(
                f"{index + 1}. {item['question']}",
                item["options"],
                key=f"quiz_answer_{index}",
            )
        submitted = st.form_submit_button("Submit answers", type="primary")

    if submitted:
        correct = sum(
            answers[index] == item["answer"]
            for index, item in enumerate(QUIZ_QUESTIONS)
        )
        attempt = {
            "score": correct,
            "total": len(QUIZ_QUESTIONS),
            "percent": round(correct / len(QUIZ_QUESTIONS) * 100),
        }
        st.session_state.quiz_attempts.append(attempt)
        st.session_state.latest_quiz = {
            **attempt,
            "answers": answers,
        }

    if st.session_state.latest_quiz:
        latest = st.session_state.latest_quiz
        st.metric("Latest score", f"{latest['score']} / {latest['total']}")
        for index, item in enumerate(QUIZ_QUESTIONS):
            selected = latest["answers"][index]
            if selected == item["answer"]:
                st.success(f"Q{index + 1}: Correct")
            else:
                st.error(f"Q{index + 1}: Correct answer — {item['answer']}")
    else:
        st.info("Choose an answer for each sample question and submit to see your score.")

with progress_tab:
    st.subheader("Learning progress")
    st.caption("Example dashboard data for the frontend prototype.")

    metric_columns = st.columns(3)
    metric_columns[0].metric("Topics covered", "4")
    metric_columns[1].metric(
        "Quiz average",
        (
            f"{round(sum(a['percent'] for a in st.session_state.quiz_attempts) / len(st.session_state.quiz_attempts))}%"
            if st.session_state.quiz_attempts
            else "72%"
        ),
    )
    metric_columns[2].metric("Needs review", "2 topics")

    st.markdown("#### Topics")
    st.progress(0.8, text="PDF fundamentals · 80%")
    st.progress(0.6, text="Information retrieval · 60%")
    st.progress(0.4, text="Prompting concepts · 40%")

    left_column, right_column = st.columns(2)
    with left_column:
        st.markdown("#### Quiz scores")
        scores = (
            [attempt["percent"] for attempt in st.session_state.quiz_attempts]
            or [60, 80, 70]
        )
        st.line_chart({"Score (%)": scores})
    with right_column:
        st.markdown("#### Suggested review")
        st.write("- Prompting concepts")
        st.write("- Information retrieval")
        st.caption("Sample weak areas; personalized analysis will be added later.")
