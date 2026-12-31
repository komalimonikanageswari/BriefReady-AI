# BriefReady AI — Clarity Crew

## Live Demo

[Open BriefReady AI](https://briefready-ai-clarity-crew.streamlit.app/)

The public app has been tested for request analysis, conflicting dates, and editing and copying the generated brief.

Round 2 working prototype for CodeOfDuty. Paste a project message, review explicit and uncertain evidence, identify missing decisions, prioritize client questions, edit a draft and copy/download it.

## Quick start (Windows PowerShell in VS Code)
Use Python 3.11 or 3.12 if available. Open this folder in VS Code, then open Terminal > New Terminal.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```
If `py -3.12` is unavailable, use `python -m venv .venv` instead. Open localhost:8501 in your browser. Offline rule-based analysis needs no API key.

## Optional Gemini AI mode
Offline review is a deterministic heuristic, not an LLM. It recognizes common digital-project wording and flags unfamiliar language for manual review. For real API-assisted extraction:
1. Obtain your own Gemini Developer API key and a currently supported model ID in [Google AI Studio](https://aistudio.google.com/).
2. Copy `.streamlit/secrets.example.toml` to `.streamlit/secrets.toml`, set `GEMINI_API_KEY` and `GEMINI_MODEL`, then restart the app. On Streamlit Cloud, put these values in app Secrets instead; never commit the key or paste it into chat.
3. Choose Gemini AI + evidence review, remove confidential information, consent, and analyze.

The optional provider sends the submitted request to Google's Gemini Developer API. [Provider terms](https://ai.google.dev/gemini-api/terms) / [API docs](https://ai.google.dev/gemini-api/docs). The model proposes exact excerpts; Pydantic validates the output, the rules check source presence, and AI-only items are marked Unclear for human review. This avoids trusting model confidence or inventing facts. The live API has not been verified without credentials; tests use a simulated response. Failure preserves the source and offers retry or offline mode; no fabricated success.

## Architecture
- `app.py`: Streamlit UI, session-only input/result, editable brief, copy and download, priority overrides.
- `briefready/engine.py`: Pydantic schema, rule extraction, exact quote validation, missing fields, conflict heuristic, impact map and readiness checklist.
- `briefready/provider.py`: optional Gemini REST adapter with JSON validation and two attempts.
- `tests/`: deterministic unit cases and Streamlit AppTest for the edit/copy workflow.

## Run tests
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

## Manual acceptance rehearsal
1. Paste a new request, e.g. "We need a mobile-friendly website for our bakery. Maybe add online orders later."
2. Website must be confirmed; ordering must be unclear; budget missing. Original evidence is visible. Only confirmed features in the checklist.
3. Paste "The client confirmed a booking form. It must launch on 15 March. Later: launch on 28 March instead? Payments can wait." Both dates need clarification; booking form is included; payments are not.
4. Edit a line in the brief, click **Apply edits**, copy from the code block using its copy icon, paste into Notepad. Download must also contain the edit.
5. When deployed, test the app, repository and PDF links in an incognito browser, without logging in.

## Deploy (after team verifies)
Create a GitHub repository for the project, add only the source and docs, never `secrets.toml`. In [Streamlit Community Cloud](https://share.streamlit.io/), select the repository, main branch and `app.py`, deploy, add optional Secrets using the dashboard. Verify public access and all functionality signed out. [Streamlit deployment docs](https://docs.streamlit.io/deploy/streamlit-community-cloud).

## Scope and limitations
The offline rule engine is English-focused and conservative, not a universal natural-language parser. Unrecognized phrasing remains Unclear, and Missing means an answer was not identified, not that absence has been proven; review it manually. Dates and budgets with multiple mentions are flagged, even if they could be different milestones/amounts. Confirmed text still needs review, and priority suggestions are not approval. No automatic email, billing, user tracking, login or persistent database. Model availability and data terms can change.

## Event disclosure and teamwork
This starter was generated with ChatGPT assistance during the Round 2 build window on Dec 31, 2026. Review, run, modify and understand it; keep your own truthful contribution and test records. Record the actual AI/tool use and significant code reuse in the updated PDF. Do not claim features, user feedback, deployment, test evidence or individual coding contributions not actually performed. The team is responsible for the final implementation and submission. Planned roles from Round 1: Monika (AI/backend/testing), Manjula (UI/integration/user testing). Update these based on actual work.
