import sys
import io
import re
import time
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

sys.path.append(".")
from app.config import VECTOR_DB, TOP_K, LLM_PROVIDER
from app.vectorstore import get_matching_chunks, delete_document_index
from app.llm import ask_llm
from app.database import save_document, get_user_documents, delete_document, save_chat_message

model = SentenceTransformer("all-MiniLM-L6-v2")

active_documents = {}

# "Is document me kya hai / summary do" jaise sawal ka matching chunk nahi hota,
# isliye aise sawalon par document ke alag-alag hisson se chunks diye jaate hain.
OVERVIEW_CHUNKS = 12
OVERVIEW_PATTERN = re.compile(
    r"\b(summar\w*|overview|outline|gist|tl;?dr|about (this|the) (doc|document|file|pdf)|"
    r"what('s| is| are| have| has| does)?\s*(in|inside|contain\w*)?\s*(this|the)?\s*(doc|document|file|pdf)|"
    r"(doc|document|file|pdf)\s*(me|mein)\s*(kya|kiske|kis)|kya (likha|hai)|iske baare|is (doc|document|file) ke)\b",
    re.IGNORECASE,
)

SYSTEM_PROMPT = (
    "You are DocuMind, a friendly assistant that helps people understand the document they uploaded. "
    "Always reply in the same language and style the user writes in (English, Hindi, Hinglish, etc.)."
)

PROMPT_TEMPLATE = """You get excerpts from the user's document and the user's latest message.
First decide what kind of message it is, then respond accordingly:

1. A question about the document's content: answer ONLY from the excerpts. If the excerpts do not contain
   the answer, say clearly that the document does not mention it. Never guess or invent details.
2. A request about the document as a whole (what is in it, summarize, overview): answer from the excerpts.
   They are samples taken from across the whole document.
3. Casual chat, greeting, thanks, or a question about how to talk to you or what you can do (for example
   language: "can I talk in Hinglish?"): reply naturally and briefly, without using the excerpts.
4. A general question unrelated to the document: say it is not covered by the document. You may add a short
   general answer, but label it clearly as "not from your document".

Your reply must start with a first line that is exactly [[DOC]] if your answer relies on the excerpts,
or [[CHAT]] if it does not. Put your answer from the second line onward.

Document excerpts:
{context}

User message: {question}
"""


def extract_text_from_pdf(file_bytes):
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        text = text + (page.extract_text() or "") + "\n"
    return text


def chunk_text(text, chunk_size=40, overlap=10):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        chunk_text_value = " ".join(chunk_words)
        chunks.append(chunk_text_value)
        start = start + chunk_size - overlap
    return chunks


def process_document(text, filename, user_id):
    chunks = chunk_text(text)
    embeddings = model.encode(chunks)
    save_document(user_id, filename, chunks, embeddings)
    active_documents[user_id] = filename
    return len(chunks)


def set_active_document(filename, user_id):
    docs = get_user_documents(user_id)
    if filename in docs:
        active_documents[user_id] = filename
        return True
    return False


def get_document_list(user_id):
    docs = get_user_documents(user_id)
    return list(docs.keys())


def remove_document(filename, user_id):
    delete_document(user_id, filename)
    delete_document_index((user_id, filename))
    if active_documents.get(user_id) == filename:
        active_documents[user_id] = None


def pick_overview_chunks(chunks, count=OVERVIEW_CHUNKS):
    """Poore document se barabar doori par chunks, original order mein."""
    if len(chunks) <= count:
        return list(chunks)
    step = len(chunks) / count
    return [chunks[int(i * step)] for i in range(count)]


def split_reply(raw):
    """Model ka [[DOC]] / [[CHAT]] marker alag karo. Marker na mile to DOC maano (sources dikhte rahenge)."""
    text = (raw or "").strip()
    match = re.match(r"^\[\[\s*(DOC|CHAT)\s*\]\]\s*", text, re.IGNORECASE)
    if match:
        return text[match.end():].strip(), match.group(1).upper() == "DOC"
    return text, True


def ask_question(query, user_id):
    active = active_documents.get(user_id)
    if not active:
        return "Please upload a document first.", []

    docs = get_user_documents(user_id)
    if active not in docs:
        return "Please upload a document first.", []

    chunks = docs[active]["chunks"]
    embeddings = docs[active]["embeddings"]

    started = time.time()
    if OVERVIEW_PATTERN.search(query):
        matched_chunks = pick_overview_chunks(chunks)
    else:
        query_embedding = model.encode(query)
        print("[ask] embedded query in %.1fs" % (time.time() - started), flush=True)
        matched_chunks = get_matching_chunks(
            VECTOR_DB, chunks, embeddings, query_embedding, TOP_K, doc_key=(user_id, active)
        )
    print("[ask] got %d chunks in %.1fs, calling LLM" % (len(matched_chunks), time.time() - started), flush=True)

    context = "\n\n".join(matched_chunks)
    prompt = PROMPT_TEMPLATE.format(context=context, question=query)

    raw_answer = ask_llm(LLM_PROVIDER, prompt, SYSTEM_PROMPT)
    print("[ask] LLM answered in %.1fs total" % (time.time() - started), flush=True)
    answer, used_document = split_reply(raw_answer)

    # Casual reply ke saath document ke "sources" dikhana galat lagta hai
    sources = matched_chunks if used_document else []

    save_chat_message(user_id, active, "user", query, [], False)
    save_chat_message(user_id, active, "bot", answer, sources, False)

    return answer, sources