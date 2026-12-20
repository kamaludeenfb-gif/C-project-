import chromadb


def get_collection(persist_dir: str = "./chroma_db", name: str = "study_mate_docs"):
    client = chromadb.PersistentClient(path=persist_dir)
    return client.get_or_create_collection(name=name)


def index_records(collection, records: list[dict]) -> int:
    if not records:
        return 0
    collection.upsert(
        ids=[r["id"] for r in records],
        documents=[r["text"] for r in records],
        metadatas=[r["metadata"] for r in records],
    )
    return len(records)
