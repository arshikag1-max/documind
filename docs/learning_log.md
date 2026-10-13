# Learning Log

## Day 1: LLM API basics
- Python 3.12 environment set up with a virtual environment.
- Connected to Gemini through the OpenAI-compatible endpoint.
- Hit a 404 error because the model name was deprecated; fixed by reading
  the error message and switching to the current model name.
- Learned: keep secrets in .env and list it in .gitignore so they never
  get pushed to GitHub.

## Day 2: Embeddings and similarity search
- Converted text into 384-number vectors using sentence-transformers.
- A vector is a point that represents the "meaning" of a sentence.
- Words that appear in similar contexts during training end up with
  similar numbers (e.g. "leave" and "vacation").
- Cosine similarity measures how close two vectors are.
- Test: a "python coding" query scored highest against "Python is a
  programming language" because their vectors are close in meaning.
- Verified: query "How many holidays do I get?" scored highest against the
  vacation and leave sentences (0.505 and 0.399), and lowest against the
  unrelated Python sentence (0.036).

## Day 3: Chunking and Chroma vector database
- Split a text document into overlapping word chunks.
- Stored each chunk's embedding in a Chroma database (saved on disk).
- Queried the database and got back the most relevant chunks with a
  distance score (lower distance = better match).

## Day 4: First working RAG
- Combined chunking, Chroma retrieval, and the LLM into one pipeline.
- Tested: "What time does lunch start?" correctly answered "1 PM" from context.
- Tested: "What is the company's revenue?" correctly answered "I don't know
  based on the documents" instead of guessing, since the answer wasn't
  in the retrieved chunks.
- Debugged a FileNotFoundError by checking the folder structure.

## Day 5: Reusable function + FAISS
- Wrapped the chunking, retrieval, and LLM call logic into a single
  ask_question(query) function.
- Benefit: can now ask multiple questions without rewriting the whole
  pipeline each time.
- Tested the function with 3 different questions (leaves, lunch timing,
  a question not in the document) and got correct answers each time.

## Day 6: FAISS vector database
- Added FAISS as a second vector database option.
- FAISS stores vectors in memory and returns index positions, not text;
  the chunk text has to be looked up manually using the returned indices.
- Chroma handles text storage automatically, FAISS is lower-level but faster.

## Day 7: Config-based system (factory pattern)
- Created an app/ folder for real project code (separate from experiments/).
- Built get_matching_chunks() which picks Chroma or FAISS based on a
  config value, without changing the calling code.
- Switched VECTOR_DB from "chroma" to "faiss" in config.py and got the
  same answer, proving the two backends are interchangeable.

## Day 8: LLM provider as a factory
- Moved the Gemini LLM call into app/llm.py behind an ask_llm() function.
- Now both the vector store and the LLM are selected through config.py,
  with no provider-specific code in the main script.
- This means adding a new provider (e.g. OpenAI) later only needs a new
  "elif" branch inside ask_llm(), not changes everywhere else.

## Day 9: FastAPI backend
- Wrapped the RAG pipeline into a FastAPI app with a POST /ask endpoint.
- Tested it using the built-in Swagger UI at /docs instead of the terminal.
- Got a 200 response with the correct answer: "Full-time employees get
  24 paid leaves every year."
- This is the piece that a UI (Streamlit) will call next.


## Day 10: Streamlit UI
- Built a simple web page with a text input and "Ask" button.
- The UI calls the FastAPI /ask endpoint using the requests library,
  instead of using Swagger UI manually.
- This is DocuMind's first real, clickable demo.

## Day 11: Document upload
- Added a POST /upload endpoint that accepts a file, reads its text,
  and reprocesses chunks and embeddings for it.
- Added a file_uploader in the Streamlit UI so a user can upload their
  own .txt file.
- Tested by uploading a recipe document; the model answered correctly
  from the new content and correctly said "I don't know" for questions
  about the old HR document.
- Noticed: one ingredient got cut off mid-chunk, showing a real
  trade-off of word-based chunking — overlap helps but doesn't fully
  solve boundary issues.

## Day 12: PDF support
- Added extract_text_from_pdf() using pypdf, reading PDF bytes with
  io.BytesIO so no file needs to be saved to disk.
- The upload endpoint now checks the file extension and routes to the
  right text extractor (.txt vs .pdf).

## Day 13: Evaluation system
- Built a test set of 5 question-keyword pairs in eval/test_questions.py.
- Built eval/run_eval.py which runs all questions and reports accuracy.
- First run: 4/5 correct (80% accuracy).
- The one failure was a stale test expectation ("1 PM"), not a system
  bug: the document's lunch time had been changed to 3 PM during Day 10
  testing, but the test case wasn't updated to match. This showed that
  test cases must stay in sync with the underlying data.
- Fixed a bug: added load_dotenv() to run_eval.py, since .env isn't
  loaded automatically outside FastAPI's entry point.


## Day 14: Retrieval experiments
- Tested TOP_K values (1, 2, 3): all gave 100% accuracy on this small
  test set, showing the document is short enough that top-1 retrieval
  already finds the right chunk.
- Attempted chunk size experiments (20, 60) but hit Gemini's free-tier
  rate limit (20 requests/day) mid-way.
- Learned: free-tier LLM APIs have strict daily quotas, which matters
  for real evaluation pipelines — production systems need either a
  paid tier or request throttling/caching to run large eval suites.


## Day 16: Dockerizing the backend
- Wrote a Dockerfile (python:3.12-slim base) and .dockerignore.
- Hit a real infra issue: Docker Desktop failed with "virtualization not
  detected." Fixed by enabling Virtual Machine Platform + WSL in Windows
  Features, then running `wsl --install` to set up WSL2 (Docker's
  requirement on Windows).
- Successfully built and ran the image; verified the API responds
  identically whether run locally or inside the container.
- Learned: containerization issues are often about the host machine's
  virtualization/OS setup, not the Dockerfile itself.


## Day 18: First React component (Landing Page hero)
- Built Navbar and Hero as separate React components inside App.jsx.
- Learned: components are JavaScript functions that return JSX (HTML-like syntax).
- Styled using a separate CSS file, with className instead of class.
- Matched a dark enterprise design (navy background, blue accent) using
  exact hex color values extracted from the reference design.


## Day 19: Feature cards section
- Added a Features component with 3 cards (icon, title, description).
- Used CSS Grid (grid-template-columns: repeat(3, 1fr)) to lay out
  the cards in equal-width columns.
- Learned: CSS Grid is better than Flexbox for equal-column layouts
  like this, where Flexbox was used for the navbar/hero instead.

## Day 20 (continued): Fixed layout width bug
- Found that Vite's default index.css had a fixed #root width (1126px)
  with margin: 0 auto, which was centering the app in a narrow column
  instead of using the full screen.
- Learned: CSS bugs aren't always in the file you're actively editing —
  a conflicting style in another file (here, the framework's default
  index.css) can silently override your own CSS.
- Fixed by stripping index.css down to just html/body/#root reset rules.


## Day 21: Dashboard page
- Built a Dashboard component with a sidebar (document list, upload
  button, user profile) and a main chat area, matching the reference
  design's split layout.
- Connected the login page to the dashboard using <Link to="/dashboard">,
  so "Access Secure Workspace" navigates to a new route.
- At this stage the chat was still static (hardcoded messages) — no
  real backend connection yet. That's the next step.

## Day 22 (continued): Debugged Gemini model availability issue
- Hit a 503 "model overloaded" error with gemini-3.6-flash.
- Debugged independently by checking available models in AI Studio and
  switching to gemini-3.8-flash in app/llm.py.
- Confirmed the full stack works end-to-end: React UI -> fetch() ->
  FastAPI -> RAG pipeline -> Gemini -> answer displayed in the chat UI.
- This is the first time the custom-built frontend successfully talks
  to the real backend, not just a static mockup.


## Day 23: Real file upload in React
- Hid the native file input and used a styled <label> to trigger it.
- Used FormData to send the file to FastAPI's /upload endpoint.
- Made the document name dynamic with useState.
- Tested with a real-world document (JAM CRM knowledge base PDF) instead
  of the sample HR policy, and the system correctly answered multiple
  follow-up questions about its contents.

## Day 24: Loading animation and error handling polish
- Replaced "Thinking..." text with an animated 3-dot typing indicator
  using CSS @keyframes and animation-delay for a staggered bounce effect.
- Improved error handling: check response.ok before parsing, and show
  a calm, user-friendly error message instead of a raw technical one.
- Styled error messages with a distinct red-tinted bubble so users can
  tell errors apart from normal answers at a glance.

## Day 25: Multi-document support
- Changed the backend from storing a single document's chunks to a
  dictionary keyed by filename, with an "active_document" pointer.
- Added /documents (list all) and /switch-document (change active one)
  endpoints.
- Used useEffect to fetch the document list once when the dashboard
  loads, and made the sidebar list dynamic with .map().
- Clicking a document in the sidebar now switches which document
  questions are answered against.