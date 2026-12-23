# FastAPI docs assistant (Week 8, Project 2)

A small retrieval-augmented generation (RAG) assistant. You ask a question about FastAPI, it finds the most relevant passages in the official FastAPI documentation, and Claude answers using only those passages. Every answer lists its sources. If the documentation does not contain the answer, it says so instead of guessing.

The project also contains the earlier Week 8 work: a first Claude API call, structured extraction of fields from emails with Pydantic validation, and a tool-use demo.

## How it works

1. `src/chunking.py` splits each markdown page by heading, then by size (800 characters, 100 overlap).
2. `src/index_docs.py` first replaces each code include line with the real code from FastAPI's `docs_src` folder (see Known limits), then embeds each chunk with `all-MiniLM-L6-v2` and stores it in a local ChromaDB folder (`chroma_db/`).
3. `src/retrieve.py` embeds the question and returns the closest chunks with their distances.
4. `src/answer.py` drops chunks that are too far away, sends the rest to `claude-sonnet-5-5` as numbered blocks, and asks for citations like `[1]`.
5. The source list is built in code from the chunk metadata, never from the model's text, so a source cannot be invented. A fixed sentence, `I do not know based on the documentation.`, is used when the documents do not answer the question.
6. `src/app.py` is a Streamlit page on top of that.

## Setup

You need Python 3.12 and your own Anthropic API key. Create a key in the [Anthropic Console](https://console.anthropic.com) and set a monthly spend limit. Never put the key in a file or commit it.

1. Create and activate a virtual environment, then install the packages. Check `python --version` first: use 3.12 (3.13 and 3.14 were not tested with these packages). If your default `python` is a different version, use the uv alternative below.

   Windows PowerShell:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   macOS or Linux:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
   If you use [uv](https://docs.astral.sh/uv/) (this is how the project was built), a uv venv has no pip, so install with uv:
   ```powershell
   uv venv --python 3.12 .venv
   .venv\Scripts\Activate.ps1
   uv pip install -r requirements.txt
   ```

2. Set the key as an environment variable.

   Windows PowerShell (this window only):
   ```powershell
   $env:ANTHROPIC_API_KEY = "paste-your-key-here"
   ```
   macOS or Linux:
   ```bash
   export ANTHROPIC_API_KEY="paste-your-key-here"
   ```

3. Download the documentation. Clone the FastAPI repository somewhere outside this project folder, then copy its English docs into `data/docs/`. The `data/docs/` folder is git-ignored.

   ```powershell
   git clone --depth 1 https://github.com/fastapi/fastapi.git ..\fastapi-src
   New-Item -ItemType Directory -Force data\docs
   Copy-Item -Recurse ..\fastapi-src\docs\en\docs\* data\docs\
   ```

4. Build the index. Run this from the project folder (`week8/llm-rag-assistant`). It takes a few minutes the first time. The `--inline-code` path is the `docs_src` folder of the FastAPI clone from step 3.

   ```
   python src/index_docs.py --collection docs_800_norelease_code_once --exclude release-notes.md --inline-code ..\fastapi-src\docs_src
   ```

   It should end with `Collection count: 1929`. The release notes are left out on purpose (see Results). If a collection of that name already exists, the script stops and tells you; pass `--rebuild` only if you want to delete and recreate it.

## Run it

Ask from the command line. It prints the answer, the sources and the token usage. A warning about unauthenticated requests to the Hugging Face Hub is harmless; it only means the embedding model loads without a login:

```
python src/answer.py "How do I upload a file using UploadFile?"
```

Start the web page:

```
streamlit run src/app.py
```

The page has a question box, the answer, a Sources section with the matching passages, a clear message when the answer is not in the docs, and a switch in the sidebar that shows every chunk sent to the model.

Run the tests (they need no API key and make no API calls):

```
pip install pytest
python -m pytest -q tests
```

## Example questions

- How do I let users log in and send a token with later requests?
- How do I serve static files such as images or CSS?
- How do I read a JSON request body using a Pydantic model?
- What is the capital of France? (declined: not in the docs)
- How do I cache endpoint responses in Redis? (declined: the docs do not explain it)

## Results so far

All numbers come from the scripts in `eval/` and the notes in `notes/`. The question sets are small, so treat them as indications, not benchmarks.

**Chunk size (15 retrieval questions, top 3 chunks):**

| Index | Chunks | Right page in top 3 | Expected phrase in top 3 |
| --- | --- | --- | --- |
| 400 characters | 5,256 | 13/15 | 2/15 |
| 800 characters (baseline) | 3,085 | 12/15 | 5/15 |
| 1600 characters | 2,332 | 11/15 | 3/15 |
| 800, release notes excluded (used) | 1,627 | 13/15 | 6/15 |

**Code inlining (20 fresh questions, k=5):** the first version of the index had no code, because the docs only contain include lines. Putting the code into the indexed text raised the score from 15.5/20 (77.5%) to 18.0/20 (90.0%). All 14 answerable questions are answered, and all 6 unanswerable or false-premise questions are still handled correctly. Cost per run rose about 18% ($0.0759 to $0.0894). A first attempt that repeated the whole code file at every reference made 238 duplicate chunks and scored worse, so the file is now inlined once per page and later references only add the highlighted lines. Details are in `notes/eval_notes.md`.

**Answers (before code inlining):** on 8 questions, all 8 answers were grounded in the retrieved chunks, 3 were fully correct, 3 were partial but said what was missing, and 2 were correctly declined as not answerable from the retrieved text. On 12 refusal-test questions (6 answerable, 6 not), all 6 answerable ones were answered with a valid source and all 6 unanswerable ones were declined.

**Cost:** about $0.004 to $0.010 per question at $2 per million input tokens and $10 per million output tokens. Output tokens include the model's hidden reasoning, so they are higher than the visible answer suggests.

## Known limits

- Code examples are only partly retrieved. The FastAPI markdown pages contain include lines such as `{* ../../docs_src/... *}` instead of code, so the index builder inlines the code from `docs_src`. Two of the 14 answerable test questions (p05, p07) still say no example is given, because the code chunk did not reach the top 5.
- Short heading-led chunks can win the search without containing the answer.
- The embedding model reads about the first 256 tokens (roughly 1,000 characters) of a chunk, so very large chunks lose their later text.
- Answers can vary from run to run: the installed SDK rejects the `temperature` setting, so it is not set.
- The distance threshold (0.6) only filters clearly off-topic questions. Questions that sound like FastAPI but are not in the docs are declined by the model's own rule.
- English documentation only, and the evaluation sets are small (20 questions, one run each).

## Project layout

```
src/        config, chunking, indexing, retrieval, answering, Streamlit app, and the extraction work
tests/      offline tests for the chunker and the answer logic
eval/       question sets, evaluation scripts and their results
notes/      what was tried, what worked and what did not
data/       email samples; data/docs/ holds the downloaded documentation (not committed)
chroma_db/  the local vector index (not committed)
```

Settings (models, chunk size, collection name, number of chunks, distance limit) live in `src/config.py`. It never contains a key.
