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