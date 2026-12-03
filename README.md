# Grounded Check

Grounded Check is a deterministic, explainable checker for comparing an AI answer with a reference policy. It splits the answer into claims and reports a verdict, reason, and matching evidence span for each claim. It can also flag required facts omitted from an answer. The lexical rules are heuristics, not semantic proof.

## Architecture

- `src/` contains the Python 3.10+ standard-library-only checker and CLI. `src/okf_loader.py` parses the OKF bundle and validates Markdown links.
- `knowledge_bundle/` contains 15 OKF v0.3 concept files: 5 policy files and 10 evaluation cases, plus the reserved navigation file `index.md` and audit log `log.md`.
- `examples/` provides backward-compatible examples and policy suites loaded from the OKF bundle.
- `api/` contains the optional FastAPI backend. It exposes the suites and bundle, grounding checks, and deterministic offline case generation (with optional OpenAI generation when `OPENAI_API_KEY` is configured).
- `frontend/` is a React + Vite review interface for editing policy text and answers, inspecting claim evidence, and navigating OKF metadata and links.
- `tests/` contains standard-library `unittest` coverage for the checker, OKF bundle, and API (API tests skip when FastAPI is unavailable).

## Reviewer verification

From the repository root, run the core checker and its test suite with Python 3.10 or newer. The core needs no third-party packages:

```powershell
python -m unittest -v
python -m src.cli --demo
```

The CLI can also check your own text:

```powershell
python -m src.cli --reference "Returns are accepted within 30 days." --answer "Returns are accepted within 30 days."
python -m src.cli --reference-file policy.txt --answer-file answer.txt --json
```

## Run the API and frontend locally

Create a virtual environment and install only the API dependencies:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r api/requirements.txt
.venv\Scripts\python.exe -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal, run the Vite development server:

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite URL shown in the terminal (usually `http://localhost:5173`). The Vite proxy forwards `/api` calls to the backend. To build the production frontend locally, run `npm run build` inside `frontend/`; when `frontend/dist/` exists, FastAPI serves the app at `/` and its assets while keeping API routes active.

## Docker deployment

Docker builds the frontend in a Node stage, then copies its output into a slim Python 3.12 runtime with Uvicorn. Start the combined app from the repository root:

```powershell
docker compose up --build
```

Then open `http://localhost:8000`. The API works offline by default. To enable optional OpenAI case generation, copy `.env.example` to `.env`, add your own key, and run Compose; never commit `.env`.

## Verdict and evidence rules

- Claims are split at sentence punctuation and semicolons. The conservative `and` rule splits coordinated clauses only when both halves look like clauses; noun lists remain together.
- Reference sentences are ranked by normalized content-token overlap. Each result includes its best evidence sentence, character offsets, score, and explanation.
- `SUPPORTED` indicates a sufficiently strong lexical match without a detected conflict. `CONTRADICTED` requires an aligned numeric or polarity conflict. `UNSUPPORTED` indicates a relevant but insufficient match; `OFF_TOPIC` indicates very little overlap.
- Numeric comparison is performed against one aligned sentence at a time. Number words are normalized, while units such as business days remain distinct.
- Required facts are checked against answer claims and returned as `present_facts` or `omitted_facts`. This is a lexical coverage signal.
- OKF source metadata is surfaced with each result. `legacy_draft` and `internal_guideline` sources include credibility notes to distinguish their authority.

## Where This Checker Gets It Wrong

- **Heavy paraphrasing and synonyms:** token overlap may miss equivalent wording or overvalue shared words that do not establish support.
- **Multi-sentence synthesis:** each claim is aligned to individual reference sentences, so a conclusion requiring evidence combined across sentences may be missed.
- **Conditional “unless” clauses:** polarity detection may mishandle scope when an answer drops or changes an exception.
- **Sarcasm and hedging:** literal token and polarity rules do not reliably interpret tone, uncertainty, or sarcastic phrasing.

With more time, I would broaden and independently review the labeled evaluation set, then report precision and recall by verdict before tuning the heuristics.
