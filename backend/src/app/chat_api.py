"""
src/app/chat_api.py
────────────────────
FastAPI backend for Elora chat.
Serves the static HTML/CSS/JS frontend and exposes a /chat POST endpoint.
"""
from __future__ import annotations

from pathlib import Path

from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator
import uuid
from typing import Optional

from src.app.service import chat_logic
from src.app.auth import get_current_user, get_authenticated_user
from src.app import wellness_service
from src.app.wellness_service import SyncPushRequest, LegacyImportRequest
from src.app import vector_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    # No SQL DB to initialize anymore
    yield

app = FastAPI(title="Elora Mental-Health Support", lifespan=lifespan)

# Serve everything inside frontend/dist
_STATIC_DIR = Path(__file__).resolve().parents[3] / "frontend" / "dist"

class OnboardingRequest(BaseModel):
    nickname: str
    gender: str
    preferred_tone: Optional[str] = None
    support_style: Optional[str] = None
    lifestyle_patterns: Optional[str] = None
    support_network: Optional[str] = None
    education: Optional[str] = None
    answers: Optional[dict] = None  # 8 question responses from onboarding
    onboarding_completed: Optional[bool] = None  # frontend sends True when questionnaire is finished

    @field_validator("nickname", "gender")
    @classmethod
    def must_not_be_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("This field is compulsory and must be filled")
        return cleaned

@app.post("/api/user/onboarding")
async def save_onboarding(req: OnboardingRequest, user: dict = Depends(get_current_user)):
    import json
    profile_data = req.model_dump(exclude_unset=True, exclude_none=True)
    
    # ChromaDB metadata only supports str/int/float — serialize complex types
    if "onboarding_completed" in profile_data:
        profile_data["onboarding_completed"] = "true" if profile_data["onboarding_completed"] else "false"
    
    # Serialize answers dict to JSON string for ChromaDB storage
    if "answers" in profile_data:
        profile_data["answers"] = json.dumps(profile_data["answers"])
    
    updated_user = vector_db.save_user_profile(user["uid"], profile_data)
    return {"status": "success", "user": updated_user}

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None # If None, creates a new session

# ── LLM Pipeline & Health API ───────────────────────────────────────────
@app.get("/api/llm/status")
async def get_llm_status_endpoint():
    """Returns the operational status of the LLM pipeline (mock vs live)."""
    from src.app.llm_client import get_llm_status
    return get_llm_status()

@app.get("/api/llm/verify")
async def verify_llm_auth_endpoint():
    """Verifies Hugging Face credentials and returns detailed diagnostics."""
    from src.app.llm_client import verify_hf_token
    return verify_hf_token()

# ── User API ──────────────────────────────────────────────────────────────
@app.get("/api/user/profile")
async def get_profile(user: dict = Depends(get_current_user)):
    import json
    # Deserialize answers JSON string back to dict for frontend
    if "answers" in user and isinstance(user["answers"], str):
        try:
            user["answers"] = json.loads(user["answers"])
        except (json.JSONDecodeError, TypeError):
            user["answers"] = {}
    return user


# ── Chat API ──────────────────────────────────────────────────────────────

@app.get("/api/chats")
async def get_chat_sessions(user: dict = Depends(get_current_user)):
    sessions = vector_db.get_user_sessions(user["uid"])
    return {"sessions": sessions}

@app.get("/api/chats/{session_id}")
async def get_chat_history(session_id: str, user: dict = Depends(get_current_user)):
    session = vector_db.get_session(session_id, user["uid"])
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = vector_db.get_chat_history(session_id)
    return {"session_id": session_id, "title": session["title"], "messages": messages}

def _build_history_pairs(full_history: list[dict]) -> list[list[Optional[str]]]:
    """Convert stored message dicts into [user_msg, bot_msg] pairs for chat_logic."""
    history_pairs: list[list[Optional[str]]] = []
    current_pair: list[Optional[str]] = [None, None]
    for m in full_history:
        if m["role"] == "user":
            if current_pair[0] is not None:
                history_pairs.append(current_pair)
                current_pair = [None, None]
            current_pair[0] = m["content"]
        elif m["role"] == "bot":
            current_pair[1] = m["content"]
            history_pairs.append(current_pair)
            current_pair = [None, None]
    if current_pair[0] is not None or current_pair[1] is not None:
        history_pairs.append(current_pair)
    return history_pairs


@app.post("/chat")
async def chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    print(f"📥 Received chat request: {req}")
    if req.session_id:
        session = vector_db.get_session(req.session_id, user["uid"])
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        full_history = vector_db.get_chat_history(req.session_id)
        history_pairs = _build_history_pairs(full_history)
    else:
        history_pairs = []

    try:
        # Generate reply before persisting messages/session so errors leave no orphan rows
        reply = chat_logic(req.message, history_pairs, user_profile=user, today=datetime.utcnow())

        if not req.session_id:
            title = "Chat: " + req.message[:20] + "..." if len(req.message) > 20 else "Chat: " + req.message
            session = vector_db.create_chat_session(user["uid"], title)
            session_id = session["id"]
        else:
            session_id = req.session_id

        vector_db.add_chat_message(session_id, role="user", content=req.message)
        vector_db.add_chat_message(session_id, role="bot", content=reply)

        return {"reply": reply, "session_id": session_id}
    except HTTPException:
        raise
    except Exception as exc:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": str(exc)})


# ── Wellness Cross-Device Synchronization Endpoints ────────────────────────

@app.get("/api/wellness/sync")
async def get_wellness_sync(
    since_rev: int = 0,
    cursor_id: Optional[str] = None,
    limit: int = 500,
    user: dict = Depends(get_authenticated_user),
):
    """
    Pulls user wellness items (planner, quotes, gratitudes, tracks)
    using composite cursor pagination (rev + doc_id).
    """
    return wellness_service.pull_sync(
        uid=user["uid"],
        since_rev=since_rev,
        cursor_id=cursor_id,
        limit=limit,
    )


@app.post("/api/wellness/sync")
async def post_wellness_sync(
    req: SyncPushRequest,
    user: dict = Depends(get_authenticated_user),
):
    """
    Applies incoming wellness mutations with Last-Write-Wins and request idempotency.
    """
    return wellness_service.push_sync(uid=user["uid"], req=req)


@app.post("/api/wellness/legacy-import")
async def post_legacy_import(
    req: LegacyImportRequest,
    user: dict = Depends(get_authenticated_user),
):
    """
    One-time migration of unauthenticated browser localStorage items.
    """
    return wellness_service.legacy_import(uid=user["uid"], req=req)


@app.delete("/api/wellness")
async def delete_wellness(
    user: dict = Depends(get_authenticated_user),
):
    """
    Deletes all user wellness data and tombstones for privacy compliance.
    """
    return wellness_service.delete_all_wellness(uid=user["uid"])


# Serve frontend/dist files safely with containment check against path traversal
@app.get("/{file_path:path}")
async def serve_static(file_path: str):
    try:
        resolved_static = _STATIC_DIR.resolve()
        requested_path = (_STATIC_DIR / file_path).resolve()
        # Verify that requested path is strictly within the static directory
        requested_path.relative_to(resolved_static)
    except (ValueError, RuntimeError):
        # Path traversal attack attempt outside of static root
        raise HTTPException(status_code=403, detail="Access denied")

    # Never fall back to SPA index.html for unknown /api routes
    if file_path == "api" or file_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint not found")

    if requested_path.is_file():
        return FileResponse(str(requested_path))
    
    # Otherwise fallback to index.html (SPA client-side routing support)
    index_file = resolved_static / "index.html"
    if index_file.is_file():
        return FileResponse(str(index_file))

    raise HTTPException(status_code=404, detail="File not found")


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
