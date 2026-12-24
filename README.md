# PERSONA — Research Workbench

PERSONA is a public, guest-access research workbench for organizing source material, extracting candidate claims, reviewing contradictions and exporting analytical reports.

## Features

- No mandatory registration and no user API keys.
- Three synthetic educational demonstration cases.
- Paste text, submit public HTML/text URL, or upload TXT, MD, CSV, JSON, HTML, PDF or DOCX.
- Metadata extraction, heuristic language detection, exact and approximate duplicate indicators.
- Candidate claim extraction with source fragments.
- Source review, evidence relationships, timeline and PDF report.
- Explicit consent, guest-session isolation and session deletion.
- Deterministic processing; no LLM is required.

## Free deployment

This repository is configured for a free Render Python web service in Frankfurt. The service sleeps after inactivity and has limited compute. Guest analysis records are held in process memory and may be lost when the service restarts or sleeps. Synthetic cases remain bundled in the source and are always available. This free profile does not provide durable user storage or guaranteed uptime.

To deploy, connect this public repository to Render and create the service from `render.yaml`. The health endpoint is `/healthz`.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`.

## Tests

```bash
pytest -q
```

## Important limitations

PERSONA is an evidence organization aid, not an automated truth engine. Extracted sentences are candidate claims. URL reachability is not proof of source reliability. Dates are text mentions. Human verification is essential. Do not submit confidential or highly sensitive material to the public free demo.

Digital-footprint review is restricted to the user's own accounts or explicitly authorized public profiles. The application does not support arbitrary-person dossiers, private-address discovery, tracking, facial recognition or location identification.

See [ARCHITECTURE.md](ARCHITECTURE.md), [PRIVACY.md](PRIVACY.md) and [SECURITY.md](SECURITY.md).
