"""
src/rag/embeddings.py
"""

import torch
from chromadb.utils import embedding_functions

MODEL_NAME = "all-MiniLM-L6-v2"
_embedding_fn: embedding_functions.SentenceTransformerEmbeddingFunction | None = None

def get_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"

def get_embedding_function() -> embedding_functions.SentenceTransformerEmbeddingFunction:
    global _embedding_fn
    if _embedding_fn is not None:
        return _embedding_fn

    device = get_device()
    try:
        # Prefer offline local cached weights to prevent unnecessary network requests and timeouts
        _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=MODEL_NAME,
            device=device,
            local_files_only=True,
        )
    except Exception:
        # Fallback to online download if not cached yet
        _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=MODEL_NAME,
            device=device,
        )
    return _embedding_fn
