
# PERSONA — Simple Evidence Review

PERSONA is a lightweight workbench for checking material a user already has. The primary interface is deliberately simple and in Russian: paste text or a public URL, optionally attach a document, confirm consent, then press **ПРОВЕРИТЬ МАТЕРИАЛ**.

## What it does

- Extracts candidate sentences from submitted text.
- Collects explicit date mentions.
- Computes SHA-256 over extracted UTF-8 text.
- Flags exact and approximate text duplicates within the same guest session.
- Creates a basic evidence relationship view and PDF report.
- Provides synthetic demonstrations that can be opened without uploading anything.
- Requires explicit consent and supports guest-session deletion.

## Important: this is not an internet search engine

PERSONA analyzes the text, URL or file the user provides. Typing a question, person's name, place or topic does not start an independent search across the web. A public URL can be fetched if it is a supported public HTML or plain-text resource. The project does not support arbitrary-person dossiers, private-address discovery, tracking, facial recognition or location identification.

Extracted sentences are candidate claims, not verified facts. Date strings are mentions, not confirmed events. Similarity is a review signal, not proof of copying or coordination. Human review is required.

## Supported inputs

- Paste text.
- Submit a public HTTP(S) URL (HTML or plain text only).
- Upload TXT, MD, CSV, JSON, HTML, PDF or DOCX (up to 5 MB).

Scanned-image OCR, image/video analysis and independent source-credibility assessment are not implemented.

## Free deployment

The repository is configured for a free Render Python web service in Frankfurt. The service may sleep after inactivity, has limited compute and uses in-memory guest records. Analyses may be lost when the process restarts. Do not submit confidential, sensitive, regulated or operational information.

## Local development

~~~bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
~~~

Open http://127.0.0.1:8000.

## Tests

~~~bash
pytest -q
~~~

See ARCHITECTURE.md, PRIVACY.md and SECURITY.md for implementation details and limitations.
