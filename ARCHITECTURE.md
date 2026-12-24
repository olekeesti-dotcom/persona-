# Architecture

PERSONA 0.2.0 is a single-process FastAPI application with a browser UI in the root service.

- FastAPI serves the UI, guest-session APIs, source ingestion and reports.
- Deterministic extraction performs SHA-256 hashing, approximate text comparison, heuristic language detection, candidate sentence extraction and date-mention collection.
- Synthetic teaching cases are bundled in source code.
- PDF reports are generated on demand with ReportLab.
- Guest analysis records are held in process memory, scoped by a random HttpOnly cookie, and pruned after seven days.
- The free Render service has no attached persistent disk or separate database.

This architecture intentionally favors zero-cost simplicity over durability. When free hosting restarts, temporary user analysis records disappear. The application remains functional and synthetic demonstrations remain available.

## Trust model

Source reachability is not authenticity. Text extraction is not claim verification. A candidate claim is not a fact. A duplicate is not proof of coordination or copying. Human review is required.
