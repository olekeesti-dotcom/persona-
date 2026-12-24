# PERSONA synthetic evaluation v1.0

## Purpose

This is a repeatable engineering benchmark for the current PERSONA prototype. It tests only narrow, observable software behaviours against deterministic gold labels. It is not a military certification, operational validation, intelligence assessment or proof that a source is true.

All 30 dossiers are fictional public-administration examples. They contain no real people, real facilities, real incidents, operational details or sensitive material.

## Run

From the repository root:

    pip install -r requirements.txt
    python evaluation/run_evaluation.py
    python evaluation/run_evaluation.py --json-out evaluation-report.json
    pytest -q

The script drives the FastAPI application through its HTTP test client, as a user-facing client would. It creates 4 documents in each of 30 isolated guest sessions (120 submissions total), requests a PDF for each analysis, checks guest isolation and deletes each session.

## Gold labels and metrics

Each dossier contains:

1. A synthetic primary bulletin.
2. An exact repost of that bulletin.
3. A lightly paraphrased syndicated copy.
4. A follow-up register whose status statement should be reviewed alongside the bulletin.

The benchmark includes sentence-level gold claims, exact date mentions, expected exact-duplicate pairs and expected near-duplicate relationships.

The report calculates precision, recall and F1 for candidate sentence extraction, date-mention extraction, exact-duplicate detection and near-duplicate detection. It also measures text SHA-256 consistency, presence of source metadata, claim-to-document-ID linkage, unreviewed status labelling, PDF generation, guest-session isolation/deletion and successful API requests.

## How to read the results

- Candidate sentence extraction measures whether the deterministic sentence splitter returns the annotated sentence strings. It does not measure whether a claim is true.
- Date extraction measures text mentions matching the benchmark labels. It does not decide whether a date is a publication date, event date or correct date.
- Duplicate metrics measure text equality or similarity against this synthetic corpus. Similarity is a review lead, not evidence of copying, coordination or common origin.
- The SHA-256 check covers the submitted UTF-8 text. It does not prove preservation of the original file bytes.
- Claim-to-document-ID linkage is intentionally measured. In this version, claims use the generic basis label "Submitted document", so granular source linkage is expected to be incomplete.
- PDF success means the endpoint returns a syntactically recognisable PDF header; it is not a visual or content-quality certification.
- Session tests exercise the in-memory guest-session behaviour in a single-process test environment. They do not certify production security.

## Known unimplemented capabilities

The report explicitly marks these as not implemented and does not count them as successful:

- Automatic contradiction detection or adjudication.
- Source credibility, authenticity, independence or ownership analysis.
- Distinguishing publication dates, event dates and dates mentioned retrospectively.
- Page, paragraph or character offsets for each claim.
- Preserving and hashing original binary uploads before extraction.
- OCR or visual analysis of scans, images or video.
- Durable storage, immutable audit logs, backups and high availability.
- Independent penetration testing and complete SSRF/DNS-rebinding hardening.

## Acceptance gate

The script currently gates only deterministic behaviours represented by this benchmark: sentence/date extraction, duplicate indicators, text hashes, PDF endpoint, guest-session isolation/deletion and API request success. Passing means the implementation matches these synthetic expectations. It does not mean the product is suitable for military use, confidential information or operational decision-making.

A qualified user evaluation would still require representative but approved data, independent reviewers, task-based comparison with a manual baseline, documented failure analysis, security review and explicit organisational approval.
