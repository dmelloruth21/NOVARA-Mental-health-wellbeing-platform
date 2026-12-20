"""
app.py
───────
Elora - Empathetic Student Mental-Health Chatbot
Entry-point. All implementation lives in src/.

Usage:
    python app.py
    (build the vector index first with: python build_rag_index.py)
"""

import os
import uvicorn

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8001))
    print(f"Elora is starting… http://127.0.0.1:{port}")
    uvicorn.run("src.app.chat_api:app", host="127.0.0.1", port=port, reload=False)
