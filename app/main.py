import sys
import time
import uuid
import random
import logging
import sqlite3

sys.path.append(".")

# load_dotenv() sabse pehle, taaki app.auth import hote waqt .env ki values available hon
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, Header, HTTPException, Depends, BackgroundTasks
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.rag import ask_question, process_document, get_document_list, set_active_document, remove_document
from app.file_extract import extract_text, FileExtractError
from app.file_store import save_original, get_original, delete_original, read_preview_text
from app.file_preview import ensure_preview, prepare_preview_quietly, needs_preview, PreviewUnavailable
from app.database import (
    create_user, get_user_by_email, get_user_by_id,
    create_session, is_session_active, deactivate_session,
    get_chat_history, clear_chat_history,
    create_shared_chat, get_shared_chat,
    get_display_names, set_display_name, delete_display_name,
)
from app.auth import (
    hash_password, verify_password, create_access_token, decode_access_token,
    verify_google_token,
)

logger = logging.getLogger("documind")

app = FastAPI(title="DocuMind")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.replace("Bearer ", "")

    if not is_session_active(token):
        raise HTTPException(status_code=401, detail="Session is no longer active")

    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user_id


class AskRequest(BaseModel):
    question: str
    filename: str | None = None


class SwitchRequest(BaseModel):
    filename: str


class RenameRequest(BaseModel):
    filename: str
    new_name: str


class SignupRequest(BaseModel):
    username: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class GoogleLoginRequest(BaseModel):
    credential: str


@app.get("/")
def home():
    return {"message": "DocuMind API is running"}


@app.post("/signup")
def signup(request: SignupRequest):
    if not request.username.strip() or not request.email.strip() or not request.password.strip():
        return {"success": False, "message": "All fields are required."}

    if len(request.password) < 8:
        return {"success": False, "message": "Password must be at least 8 characters."}

    existing_user = get_user_by_email(request.email)
    if existing_user:
        return {"success": False, "message": "Email already registered."}

    hashed = hash_password(request.password)

    try:
        user_id = create_user(request.username, request.email, hashed)
    except sqlite3.IntegrityError:
        # username UNIQUE hai: same naam pehle se kisi ne le rakha hai
        return {"success": False, "message": "This name is already taken. Please use a different name."}

    token, expire = create_access_token(user_id)
    create_session(user_id, token, expire.isoformat())

    return {"success": True, "token": token, "name": request.username}


@app.post("/login")
def login(request: LoginRequest):
    user = get_user_by_email(request.email)
    if not user:
        return {"success": False, "message": "Invalid email or password."}

    if not verify_password(request.password, user["hashed_password"]):
        return {"success": False, "message": "Invalid email or password."}

    token, expire = create_access_token(user["user_id"])
    create_session(user["user_id"], token, expire.isoformat())

    return {"success": True, "token": token, "name": user["username"]}


def create_google_user(base_name, email):
    """
    Naya Google user banata hai. users.username UNIQUE hai, isliye naam
    already taken ho to naam ke end mein random number lagakar dobara try karta hai.
    Returns (user_id, username) ya (None, None) agar 5 koshish ke baad bhi fail ho.
    """
    fake_password_hash = hash_password(str(uuid.uuid4()))
    username = base_name

    for attempt in range(5):
        try:
            user_id = create_user(username, email, fake_password_hash)
            return user_id, username
        except sqlite3.IntegrityError:
            # Parallel request ne isi email ka user bana diya ho to wahi use karo
            existing = get_user_by_email(email)
            if existing:
                return existing["user_id"], existing["username"]
            # Warna username clash tha: suffix lagao
            username = base_name + " " + str(random.randint(1000, 9999))

    return None, None


@app.post("/google-login")
def google_login(request: GoogleLoginRequest):
    try:
        google_user = verify_google_token(request.credential)
    except Exception:
        logger.exception("Google token verification failed")
        return {"success": False, "message": "Google verification failed."}

    if not google_user:
        return {"success": False, "message": "Google verification failed."}

    try:
        email = google_user["email"]
        base_name = (google_user.get("name") or email.split("@")[0]).strip()

        existing_user = get_user_by_email(email)

        if existing_user:
            user_id = existing_user["user_id"]
            name = existing_user["username"]
        else:
            user_id, name = create_google_user(base_name, email)
            if user_id is None:
                return {"success": False, "message": "Could not create your account. Please try again."}

        token, expire = create_access_token(user_id)
        create_session(user_id, token, expire.isoformat())
    except Exception:
        # JSON response dena zaroori hai: unhandled 500 par CORS header nahi lagta
        # aur browser ise "Could not reach the server" bana deta hai.
        logger.exception("google-login failed")
        return {"success": False, "message": "Google sign-in failed. Please try again."}

    return {"success": True, "token": token, "name": name}


@app.post("/logout")
def logout(user_id: str = Depends(get_current_user), authorization: str = Header(None)):
    token = authorization.replace("Bearer ", "")
    deactivate_session(token)
    return {"success": True}


RETRYABLE_STATUS = (429, 500, 502, 503, 504)
TIMEOUT_ERRORS = ("LLMTimeout", "APITimeoutError", "APIConnectionError", "ReadTimeout", "ConnectTimeout")


def ask_with_retry(question, user_id, attempts=3):
    """
    LLM provider (Gemini) kabhi kabhi 503 "high demand" deta hai. Ye aksar kuch seconds mein thik ho jata hai,
    isliye 2s, 4s ke gap se retry karo. Dusre errors (jaise wrong API key) turant upar jaate hain.
    """
    for attempt in range(1, attempts + 1):
        try:
            return ask_question(question, user_id)
        except Exception as error:
            status = getattr(error, "status_code", None)
            timed_out = type(error).__name__ in TIMEOUT_ERRORS
            if status not in RETRYABLE_STATUS and not timed_out:
                raise
            # Timeout par sirf ek hi retry: har koshish 30-40 second leti hai, user ko bahut intezaar na karna pade
            limit = min(attempts, 2) if timed_out else attempts
            logger.warning("LLM %s, attempt %d of %d", "timed out" if timed_out else "busy (status %s)" % status, attempt, limit)
            if attempt >= limit:
                raise HTTPException(status_code=503, detail="The AI service is busy right now. Please try again in a moment.")
            time.sleep(2 * attempt)


@app.post("/ask")
def ask(request: AskRequest, user_id: str = Depends(get_current_user)):
    # Frontend jis document ke liye sawal puchh raha hai, usi ko active karo.
    # Isse beech mein document switch hone par bhi sawal sahi document se answer hota hai.
    if request.filename:
        set_active_document(request.filename, user_id)

    answer, sources = ask_with_retry(request.question, user_id)
    return {"question": request.question, "answer": answer, "sources": sources}


@app.post("/upload")
async def upload(background_tasks: BackgroundTasks, file: UploadFile = File(...), user_id: str = Depends(get_current_user)):
    content = await file.read()

    try:
        # OCR dheema ho sakta hai: threadpool mein chalao taaki baaki requests na ruken
        text = await run_in_threadpool(extract_text, file.filename, content)
    except FileExtractError as error:
        # 400 + readable message: frontend ise seedha user ko dikhata hai
        raise HTTPException(status_code=400, detail=str(error))

    num_chunks = process_document(text, file.filename, user_id)

    # Original file save karo, taaki user baad mein "View document" kar sake.
    # Fail hone par upload fail nahi hota: document search ke liye ready hai, bas view nahi hoga.
    try:
        save_original(user_id, file.filename, content)
    except Exception:
        logger.exception("Could not store original file %s", file.filename)
    else:
        # Word/Excel/PowerPoint ka PDF preview background mein bana lo, taaki View turant khule
        if needs_preview(file.filename):
            background_tasks.add_task(prepare_preview_quietly, user_id, file.filename)

    return {"filename": file.filename, "chunks_created": num_chunks}


@app.get("/documents")
def list_documents(user_id: str = Depends(get_current_user)):
    return {"documents": get_document_list(user_id), "names": get_display_names(user_id)}


@app.post("/switch-document")
def switch_document(request: SwitchRequest, user_id: str = Depends(get_current_user)):
    success = set_active_document(request.filename, user_id)
    return {"success": success}


@app.get("/chat-history/{filename}")
def chat_history(filename: str, user_id: str = Depends(get_current_user)):
    history = get_chat_history(user_id, filename)
    return {"messages": history}


@app.delete("/documents/{filename}")
def delete_document_endpoint(filename: str, user_id: str = Depends(get_current_user)):
    remove_document(filename, user_id)
    delete_display_name(user_id, filename)
    delete_original(user_id, filename)
    return {"success": True}


@app.post("/clear-chat/{filename}")
def clear_chat(filename: str, user_id: str = Depends(get_current_user)):
    clear_chat_history(user_id, filename)
    return {"success": True}


@app.post("/share-chat/{filename}")
def share_chat(filename: str, user_id: str = Depends(get_current_user)):
    history = get_chat_history(user_id, filename)
    if not history:
        return {"success": False, "message": "No chat to share yet. Ask a question first."}

    # Sirf role/text/isError share hota hai. Raw document chunks (sources) share nahi hote.
    snapshot = []
    for msg in history:
        snapshot.append({
            "role": msg["role"],
            "text": msg["text"],
            "isError": msg["isError"],
        })

    shown_name = get_display_names(user_id).get(filename, filename)
    share_id = create_shared_chat(user_id, shown_name, snapshot)
    return {"success": True, "share_id": share_id}


@app.get("/shared/{share_id}")
def view_shared_chat(share_id: str):
    # Public endpoint: login nahi chahiye. share_id unguessable random token hai.
    shared = get_shared_chat(share_id)
    if not shared:
        return {"success": False, "message": "This shared chat is not available."}
    return {"success": True, "filename": shared["filename"], "messages": shared["messages"]}


@app.post("/rename-document")
def rename_document(request: RenameRequest, user_id: str = Depends(get_current_user)):
    new_name = request.new_name.strip()
    if not new_name:
        return {"success": False, "message": "Name cannot be empty."}
    if len(new_name) > 100:
        return {"success": False, "message": "Name is too long (max 100 characters)."}

    documents = get_document_list(user_id)
    if request.filename not in documents:
        return {"success": False, "message": "Document not found."}

    # Doosre document ka naam (ya display name) same na ho, warna sidebar mein confusion hoga
    names = get_display_names(user_id)
    for other in documents:
        if other != request.filename and names.get(other, other).lower() == new_name.lower():
            return {"success": False, "message": "Another document already has this name."}

    set_display_name(user_id, request.filename, new_name)
    return {"success": True, "name": new_name}


@app.get("/documents/{filename}/file")
def get_document_file_endpoint(filename: str, download: bool = False, user_id: str = Depends(get_current_user)):
    stored = get_original(user_id, filename)
    if not stored:
        raise HTTPException(status_code=404, detail="Original file is not available. Re-upload the document to enable viewing.")

    path, content_type = stored
    return FileResponse(
        path,
        media_type=content_type,
        filename=filename,
        content_disposition_type="attachment" if download else "inline",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@app.get("/documents/{filename}/text")
def get_document_text(filename: str, user_id: str = Depends(get_current_user)):
    if filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="PDF files are viewed through the file endpoint.")

    try:
        preview = read_preview_text(user_id, filename)
    except FileExtractError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if preview is None:
        raise HTTPException(status_code=404, detail="Original file is not available. Re-upload the document to enable viewing.")

    text, truncated, kind = preview
    return {"text": text, "truncated": truncated, "kind": kind}


@app.get("/documents/{filename}/preview")
def get_document_preview_endpoint(filename: str, user_id: str = Depends(get_current_user)):
    # Word/Excel/PowerPoint ko PDF mein badal kar deta hai, taaki wo original jaisa dikhe
    if not needs_preview(filename):
        raise HTTPException(status_code=400, detail="Preview is only generated for Word, Excel and PowerPoint files.")

    try:
        path = ensure_preview(user_id, filename)
    except PreviewUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error))

    if path is None:
        raise HTTPException(status_code=404, detail="Original file is not available. Re-upload the document to enable viewing.")

    return FileResponse(
        path,
        media_type="application/pdf",
        content_disposition_type="inline",
        headers={"X-Content-Type-Options": "nosniff"},
    )