# PERSONA — Research Workbench

A privacy-conscious, browser-based tool for organizing documents into reviewable evidence records. The application includes three synthetic educational cases and a deterministic analysis engine; no user API key or external LLM is required.

## Launch

This repository contains the tested PERSONA 0.1.0 source bundle in `release/source-parts/`. The root Dockerfile reconstructs the archive during image build and launches the FastAPI application.

For a local checkout, reassemble and extract the source with:

```bash
cat release/source-parts/*.b64 | base64 -d > persona-source.zip
unzip persona-source.zip
cd PERSONA
pip install -r requirements.txt
PERSONA_COOKIE_SECURE=false uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Free deployment profile

The Render service is configured for the free web-service plan. It uses ephemeral local SQLite storage: analysis records are session-scoped and expire, but can be lost when the free instance restarts or spins down. The synthetic case library is part of the source bundle and remains available. A paid persistent disk or managed database is needed for durable user analysis storage.

## Analytical limits

PERSONA is an evidence organization tool, not an automated truth engine. Claims are extracted heuristically, source reachability does not prove accuracy, similarity is a review signal rather than proof of copying, and human verification remains essential.

It does not provide arbitrary-person dossiers, private-address discovery, tracking, facial recognition, or location identification. Digital-footprint reviews must concern the user's own accounts or explicitly authorized public profiles.

## Privacy and security

The source bundle includes `PRIVACY.md`, `SECURITY.md`, tests, a CI workflow, architecture notes, deployment notes, upload limits, URL safety checks, session isolation, and data deletion controls. Do not submit highly sensitive or confidential records to this public demonstration instance.

## Repository layout

- `Dockerfile` — root deployment image definition
- `render.yaml` — free Render service blueprint
- `release/source-parts/` — source archive in base64 text fragments
- Reassembled source includes `app/`, `data/`, `migrations/`, `tests/`, and detailed docs.

## License

No license is granted. All rights reserved unless a separate license is added.
