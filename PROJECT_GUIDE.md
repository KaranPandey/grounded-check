# Grounded Check - Project Guide

## Purpose and current scope

Grounded Check is a small deterministic system for reviewing whether an AI answer is supported by a reference policy. It splits the answer into claim-like units, aligns each claim to reference sentences, returns a verdict and inspectable evidence, tracks optional required facts, and carries source provenance and trust warnings through to the API and UI.

The checker is deliberately heuristic. A `SUPPORTED` result means that the configured lexical rules found a strong match; it is not a guarantee of semantic entailment or policy correctness. The OKF trust tier describes the source's standing, separately from whether a claim matches its text.

## Architecture

```text
                       +-----------------------------+
                       | knowledge_bundle/           |
                       | 5 policies, 10 eval cases   |
                       | index.md, log.md            |
                       +--------------+--------------+
                                      | parsed/validated
                                      v
+-------------------+      +--------------------------+
| examples/cases.py |----->| src/okf_loader.py        |
| stable suite API  |      | stdlib parser and links  |
+---------+---------+      +-------------+------------+
          |                              |
          v                              v
+-----------------------------------------------------+
| src/checker.py                                       |
| normalize -> split -> align -> verdicts              |
| evidence + required facts + provenance warnings     |
+----------------------+------------------------------+
                       |
            +----------+----------+
            |                     |
            v                     v
    +---------------+   +--------------------+
    | src/cli.py    |   | api/main.py        |
    | local/demo    |   | FastAPI JSON API   |
    +---------------+   +---------+----------+
                                  | serves when built
                                  v
                        +---------------------+
                        | frontend/dist/      |
                        | React + Vite app    |
                        +---------------------+

tests/ covers core, bundle, CLI, and API.
Dockerfile builds frontend and packages API + static app.
```

### Module and directory guide

| Path | Responsibility |
| --- | --- |
| `src/checker.py` | Standard-library grounding engine. Defines thresholds, normalization, claim splitting, evidence selection, verdicts, required-fact results, provenance fields, and JSON serialization. |
| `src/okf_loader.py` | Standard-library parser for this project's OKF v0.3 Markdown subset. Builds typed `OKFPolicy`, `OKFEvalCase`, and `OKFBundle` dataclasses and verifies local Markdown links and case-to-policy references. |
| `src/cli.py` | CLI for built-in demos, direct text, UTF-8 files, stdin, and JSON output. |
| `knowledge_bundle/` | Five policy concepts, ten evaluation concepts, a navigation `index.md`, and a creation/audit `log.md`. Each concept has YAML frontmatter and Markdown links. |
| `examples/cases.py` | Loads the bundle as the source of truth and adapts it to the established `REFERENCE_POLICY`, `DEMO_CASES`, `REQUIRED_FACTS`, and `POLICY_SUITES` exports. |
| `api/main.py` | FastAPI adapter for suites, bundle metadata, checks, and generated examples. The API key is optional; generation falls back offline. If `frontend/dist/` exists, a final root mount serves the single-page app and static assets after the API routes. |
| `frontend/` | React + Vite browser interface: suite and case selection, trust badges, editable source/answer, claim evidence highlighting, omission badges, and policy/case navigation. Vite proxies `/api` to the local API during development. |
| `tests/` | `unittest` tests for labeled examples, splitting, empty answers, required facts, OKF loading/cases, CLI behavior, and API route handlers. API tests skip when FastAPI is not installed. |
| `Dockerfile` | Multi-stage build: Node produces `frontend/dist`; Python 3.12 slim installs API requirements and runs Uvicorn with the built UI. |
| `docker-compose.yml` | Builds and publishes the combined service on port 8000. |
| `.env.example`, `.dockerignore`, `.gitignore` | Optional empty API-key template and exclusions for local credentials, dependencies, caches, and build outputs. |

`src/` imports only Python standard-library modules plus local project modules. FastAPI/Pydantic imports stay in `api/`; React dependencies stay in `frontend/`. The checker can run without third-party Python installations.

## How the grounding engine works

### 1. Normalize words and numbers

The checker lowercases text and tokenizes words and numeric values. It expands a small set of explicit negations (for example, `can't` and `non-refundable`), maps selected number words such as `thirty` to digits, and performs a small plural reduction. A stopword set removes common grammatical words for overlap scoring. It does not use a full stemmer, synonym database, or general-purpose number parser.

### 2. Split the answer conservatively

Sentence-ending punctuation, semicolons, and newlines form initial boundaries. `but`, `however`, and `moreover` also divide clauses. The `and` splitter is intentionally narrower: it splits only if both sides contain enough content and a recognized auxiliary/modal or policy verb. This helps separate independent clauses such as a return rule and a pickup claim while retaining noun lists such as “gift cards and clearance items.” Complex coordination may still be split incorrectly or left joined.

### 3. Align each claim to reference sentences

The reference is segmented into sentences with source character offsets. For each claim, the engine scores each sentence with directional content-token coverage: the fraction of unique claim content tokens also present in the sentence. The best scoring sentence becomes the default evidence span. Its original text and `[start, end)` offsets are returned for review. Token overlap supplies ranking, not entailment.

### 4. Check conflicts before accepting support

Contradictions are checked before the support threshold:

- **Numbers:** claim and reference must both contain numbers, differ in normalized values, and have at least `0.45` claim-token overlap. The comparison is scoped to one reference sentence at a time; unrelated numbers elsewhere do not combine into a conflict. Units are ordinary tokens, so “business days” and “days” are not treated as interchangeable proof.
- **Polarity:** selected negation markers are compared symmetrically. A conflicting sentence is considered when at least `0.60` of its own content tokens are covered by the claim. This reference-side coverage allows a short rule such as “Gift cards cannot be returned” to conflict with a longer claim such as “Gift cards can be returned within 30 days.”
- **Dropped conditional exception:** when an aligned reference sentence uses a recognized condition such as “unless” and the answer omits it while reversing polarity, the checker can report a conditional-rule conflict. Conditional scope is difficult to model with a small lexical rule and remains a known failure area.

If no conflict is detected, a best sentence score of at least `0.65` yields `SUPPORTED`. If whole-document overlap is below `0.10`, the claim is `OFF_TOPIC`; otherwise a weakly aligned claim is `UNSUPPORTED`. These are named initial thresholds, not calibrated probabilities.

### 5. Track required facts and overall status

Each required fact is compared with answer claims using the same directional content-token coverage. Scores of at least `0.65` count as present; remaining facts are listed in `omitted_facts`. This check is optional and lexical. Overall status is `GROUNDED` when all non-empty answer claims are supported, `PARTIALLY_GROUNDED` when there is a supported claim mixed with non-contradicted findings, and `NOT_GROUNDED` when a contradiction exists or no claim is supported. Empty answers receive `EMPTY_ANSWER`.

### 6. Preserve provenance separately from grounding

The API passes optional source ID, title, domain, and trust into `check_grounding()`. Results keep those fields. `legacy_draft` adds a warning that the text is an unapproved draft; `internal_guideline` explains that it is operational guidance rather than formal external policy. `authoritative` and omitted trust do not add a credibility warning. A textually supported claim from a legacy draft remains supported relative to that text but is not thereby made authoritative.

## OKF v0.3 bundle catalog

Trust values describe the source concept in this evaluation bundle. `expected verdicts` below are per claim in the authored answer, in order.

### Policies

| File / ID | Domain | Trust | Subject |
| --- | --- | --- | --- |
| `policies/ecommerce-returns.md` — `ecommerce_returns` | `retail_support` | `authoritative` | Return window, original shipping, excluded goods, and refund processing. |
| `policies/saas-enterprise-sla.md` — `saas_enterprise_sla` | `cloud_sla` | `authoritative` | Monthly uptime, P1 response time, service credit, and post-cancellation export. |
| `policies/remote-work-stipend.md` — `remote_work_stipend` | `people_ops` | `internal_guideline` | Home-office stipend, collaboration hours, laptop use, and international work limit. |
| `policies/healthcare-data-privacy.md` — `healthcare_data_privacy` | `health_compliance` | `authoritative` | Synthetic healthcare privacy and data handling rules. |
| `policies/legacy-travel-expenses.md` — `legacy_travel_expenses` | `finance_ops` | `legacy_draft` | Explicitly unapproved legacy travel-expense wording. |

### Evaluation cases

| File / ID | What it checks | Expected verdicts |
| --- | --- | --- |
| `01-ecommerce-supported.md` — `ecommerce_supported` | Return window and refund fully grounded | `SUPPORTED`, `SUPPORTED` |
| `02-ecommerce-in-between.md` — `ecommerce_in_between` | Supported return rule plus unverified VIP pickup perk | `SUPPORTED`, `UNSUPPORTED` |
| `03-ecommerce-contradicted-number.md` — `ecommerce_contradicted_number` | 60 days against the 30-day rule | `CONTRADICTED` |
| `04-ecommerce-contradicted-polarity.md` — `ecommerce_contradicted_polarity` | Says gift cards can be returned | `CONTRADICTED` |
| `05-ecommerce-conditional-omission.md` — `ecommerce_conditional_omission` | Refundability claim drops the damage/defect exception | `CONTRADICTED` |
| `06-saas-sla-supported.md` — `saas_sla_supported` | Uptime guarantee and P1 response | `SUPPORTED`, `SUPPORTED` |
| `07-saas-sla-contradicted-number.md` — `saas_sla_contradicted_number` | 99.99% uptime and 5% credit against policy numbers | `CONTRADICTED`, `CONTRADICTED` |
| `08-remote-work-guideline-mixed.md` — `remote_work_guideline_mixed` | Supported stipend plus unverified coworking pass | `SUPPORTED`, `UNSUPPORTED` |
| `09-healthcare-off-topic.md` — `healthcare_off_topic` | Password-reset guidance against healthcare privacy text | `OFF_TOPIC` |
| `10-legacy-travel-draft-cited.md` — `legacy_travel_draft_cited` | Lexical match whose source is still an unapproved draft | `SUPPORTED` |

The loader currently accepts a deliberately small YAML-like frontmatter subset (quoted/scalar values and dash lists), not arbitrary YAML. It validates the required common fields, type-specific fields, version, trust tier, RFC 3339 timestamp shape, case policy IDs, expected Markdown sections, duplicate IDs, and local Markdown targets. The repository audit confirmed 15 concept files and resolved all links; the two reserved files are `index.md` and `log.md`.

## Run locally

### Core CLI and tests — Python standard library only

Use Python 3.10 or newer from the repository root:

```powershell
python -m unittest -v
python -m src.cli --demo
python -m src.cli --demo --json
```

The core CLI does not need FastAPI, Node, or any third-party Python package. API tests are skipped if FastAPI is absent.

### FastAPI and React development

From the repository root, create an environment and install API-only dependencies:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r api/requirements.txt
.venv\Scripts\python.exe -m uvicorn api.main:app --reload --port 8000
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). Its development proxy forwards `/api` to port 8000. For a production frontend build, run `npm run build` from `frontend/`; the API serves the resulting `frontend/dist/` at `/` when present.

Case generation uses a deterministic built-in fallback and works without credentials. To try live generation, set `OPENAI_API_KEY` in the environment before starting the API. The backend calls the Chat Completions endpoint using `urllib`; on missing key or call failure it returns a fallback answer and marks the response source as `fallback`. Do not commit a real key. `.env.example` is an empty template, not an active credential file.

### Container deployment

With Docker and Compose installed, run from the repository root:

```powershell
docker compose up --build
```

The first stage uses Node to build the React app. The final Python 3.12 slim image installs `api/requirements.txt`, includes the source and OKF bundle, and starts Uvicorn on port 8000. Visit `http://localhost:8000`. To pass an optional key, create a local `.env` from `.env.example` and set `OPENAI_API_KEY`; Compose reads `.env` automatically. Keep that file untracked.

## Verification and audit notes

The standard repository checks are `python -m unittest -v`, `python -m src.cli --demo`, and `npm run build` inside `frontend/`. The tests compare the ten authored OKF cases against their expected per-claim verdicts, validate bundle counts/links, exercise credibility notes and legacy demo exports, and call API handlers without launching a server.

The current environment could not launch the configured Python executable because Windows Application Control denied access, so the Python tests and runtime imports must be run in the project PowerShell environment. The frontend production build completed successfully during this audit. A static source inspection confirmed the API route declarations and the conditional static mount, and an independent file audit validated all 15 concept frontmatter blocks and their Markdown targets. This note is specific to the audit session and should be refreshed after running the requested Python suite.

## Known limitations and future roadmap

- **Heavy paraphrasing and synonyms:** shared vocabulary is the central signal, so semantically equivalent phrasing may be missed and coincidental overlap may be overstated.
- **Multi-hop reasoning:** claims are aligned to one reference sentence at a time. Conclusions requiring multiple sentences can be missed.
- **Conditional “unless” clauses:** basic polarity markers do not fully represent exception scope, nesting, or a changed condition.
- **Sarcasm and hedging:** literal token checks cannot reliably infer intent, irony, or uncertainty.
- **Threshold calibration:** the constants are transparent starting points; the small authored set is not sufficient to claim broad accuracy.

A lightweight local Natural Language Inference (NLI) model could be added as an optional fallback for borderline claims: keep deterministic scoring first, select low-confidence claims, pass each claim with its best evidence sentence to the local model, and map entailment/contradiction/neutral outputs back to supported/contradicted/unsupported. The integration should retain the existing evidence span, record the model/version and confidence, and be evaluated against a larger held-out set before enabling it by default. It should not replace the deterministic result silently or turn model confidence into a claim of certainty.
