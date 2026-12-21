# AI StudyMate

AI StudyMate is a Streamlit app for extracting text and metadata from PDFs and indexing the page chunks in ChromaDB.

## Architecture

See the [AI StudyMate architecture diagram](docs/architecture.md).

## Setup

From the project directory, create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
```

```bash
# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your API keys locally. Do not commit `.env`:

```bash
cp .env.example .env
```

On Windows, you can copy the file with:

```powershell
Copy-Item .env.example .env
```

## Run

```bash
streamlit run app.py
```
