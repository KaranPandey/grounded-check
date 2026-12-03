# Project Instructions

## Purpose
Build a deterministic, explainable policy-grounding checker with a local web interface.
The checker accepts a reference document and an AI answer, then returns per-claim findings.

## Repository architecture
- `src/`: importable checker and CLI; Python 3.10+ standard library ONLY.
- `knowledge_bundle/`: Open Knowledge Format (OKF) bundle and its manifest/assets.
- `examples/`: self-written policy suites, required facts, and labeled sample answers.
- `api/`: optional FastAPI HTTP adapter; third-party Python requirements are isolated here.
- `frontend/`: React + Vite interactive evidence-review interface.
- `tests/`: standard-library `unittest` tests for checker, examples, and API handlers.
- Root `api/main.py` serves the built `frontend/dist/` single-page app when that directory exists, while its `/api/` routes remain available.
- Root `Dockerfile` and `docker-compose.yml` build the frontend with Node and run FastAPI + Uvicorn in Python 3.12; `.env.example` contains only an empty optional API-key placeholder.
- Root `README.md` documents architecture, local setup, reviewer commands, Docker deployment, and known limitations.

## Design boundaries
- Keep all imports in `src/` Python 3.10+ standard library only.
- Do not add third-party imports to `src/`; API dependencies belong in `api/requirements.txt`.
- The checker must remain deterministic, inspectable, and independent of network services.
- Keep claim verdicts, evidence spans, and omission results explicit in structured outputs.
- Treat lexical scores as heuristics, not proof of semantic entailment.
- Never special-case example IDs or hardcode expected verdicts in checker logic.
- Do not commit credentials, `.env` files, or generated dependency/build directories.

## Coding conventions
- Add type hints to public functions and dataclass fields.
- Use dataclasses for structured checker inputs and results where useful.
- Give public modules, classes, and functions concise docstrings.
- Keep functions focused; name and document thresholds and normalization rules.
- Prefer clear standard-library code over clever regular expressions.
- Preserve source text and character offsets for evidence spans where practical.
- Keep frontend styling custom and lightweight; avoid heavy UI component libraries.

## Verification
Run from the repository root after implementation:
- `.venv\Scripts\python.exe -m unittest -v` when the project virtual environment exists.
- `python -m unittest -v` otherwise.
- `python -m src.cli --demo` to check the command-line example.
- `npm run build` from `frontend/` after frontend changes.
- `docker compose up --build` from the repository root to build and run the combined deployment.

Do not claim verification passed unless the listed command was actually run.
