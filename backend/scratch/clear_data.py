"""
backend/scratch/clear_data.py
─────────────────────────────
Utility script to clear user chat history and sessions stored in ChromaDB
without touching the RAG knowledge/empathy vector collections.

Usage:
    python backend/scratch/clear_data.py
    python backend/scratch/clear_data.py --include-profiles
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import chromadb

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from src.app.vector_db import (
    DB_PATH,
    MESSAGE_COLLECTION,
    SESSION_COLLECTION,
    USER_COLLECTION,
)


def _clear_collection(client: chromadb.ClientAPI, name: str) -> int:
    """Delete all records from `name` in chunks without dropping collection config."""
    existing_names = {col.name for col in client.list_collections()}
    if name not in existing_names:
        print(f"ℹ️ Collection '{name}' does not exist; nothing to clear.")
        return 0

    col = client.get_collection(name=name)
    ids = col.get(include=[])["ids"]
    if not ids:
        print(f"ℹ️ Collection '{name}' is already empty.")
        return 0

    for i in range(0, len(ids), 500):
        col.delete(ids=ids[i : i + 500])

    print(f"✅ Cleared {len(ids)} record(s) from '{name}'.")
    return len(ids)


def clear_chat_data(db_path: str | Path = DB_PATH, include_profiles: bool = False) -> dict[str, int]:
    """Clear chat messages/sessions (and optionally user profiles) from ChromaDB."""
    path = Path(db_path)
    if not path.exists():
        print(f"ℹ️ ChromaDB directory not found at {path}; nothing to clear.")
        return {}

    client = chromadb.PersistentClient(path=str(path))
    targets = [MESSAGE_COLLECTION, SESSION_COLLECTION]
    if include_profiles:
        targets.append(USER_COLLECTION)

    return {name: _clear_collection(client, name) for name in targets}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clear chat data from ChromaDB.")
    parser.add_argument(
        "--include-profiles",
        action="store_true",
        help="Also clear stored user profiles.",
    )
    args = parser.parse_args()

    clear_chat_data(include_profiles=args.include_profiles)
    print("\n✨ Database has been reset. You can start fresh now!")
