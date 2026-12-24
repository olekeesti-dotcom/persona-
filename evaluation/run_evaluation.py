"""Run the PERSONA synthetic evaluation benchmark through the HTTP API."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from evaluation.benchmark import build_benchmark
from main import VERSION, app


def prf(expected, actual):
    true_positive = len(expected & actual)
    false_positive = len(actual - expected)
    false_negative = len(expected - actual)
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 1.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def evaluate():
    dossiers = build_benchmark()
    expected_claims, predicted_claims = set(), set()
    expected_dates, predicted_dates = set(), set()
    expected_exact, predicted_exact = set(), set()
    expected_near, predicted_near = set(), set()

    request_total = request_passed = 0
    hash_total = hash_passed = 0
    metadata_total = metadata_passed = 0
    provenance_total = provenance_passed = 0
    unreviewed_total = unreviewed_passed = 0
    pdf_total = pdf_passed = 0
    isolation_total = isolation_passed = 0
    deletion_total = deletion_passed = 0
    manual_review_pairs = 0
    errors = []

    for dossier in dossiers:
        manual_review_pairs += len(dossier["manual_review_pairs"])
        with TestClient(app) as client:
            actual_doc_ids = {}

            for doc_index, document in enumerate(dossier["documents"]):
                key = (dossier["id"], doc_index)
                for claim in document["expected_claims"]:
                    expected_claims.add((key, claim))
                for mentioned_date in document["expected_dates"]:
                    expected_dates.add((key, mentioned_date))

                expected_exact_ref = document["expected_exact_duplicate_of"]
                if expected_exact_ref is not None:
                    expected_exact.add((dossier["id"], doc_index, expected_exact_ref))
                for ref_index in document["expected_near_duplicate_of"]:
                    expected_near.add((dossier["id"], doc_index, ref_index))

                request_total += 1
                response = client.post(
                    "/api/analyze/text",
                    json={
                        "title": document["title"],
                        "text": document["text"],
                        "consent": True,
                    },
                )
                if response.status_code != 200:
                    errors.append({
                        "dossier": dossier["id"],
                        "document": doc_index,
                        "stage": "analyze",
                        "status": response.status_code,
                        "detail": response.text[:300],
                    })
                    continue

                request_passed += 1
                payload = response.json()
                source_doc = payload["documents"][0]
                actual_doc_id = source_doc["id"]
                actual_doc_ids[doc_index] = actual_doc_id

                for claim in payload.get("claims", []):
                    predicted_claims.add((key, claim.get("text", "")))
                    provenance_total += 1
                    basis = str(claim.get("basis", ""))
                    if actual_doc_id and actual_doc_id in basis:
                        provenance_passed += 1
                    unreviewed_total += 1
                    if claim.get("status") == "unreviewed":
                        unreviewed_passed += 1

                for mentioned_date in source_doc.get("dates", []):
                    predicted_dates.add((key, mentioned_date))

                hash_total += 1
                expected_hash = hashlib.sha256(document["text"].encode("utf-8")).hexdigest()
                if source_doc.get("sha256") == expected_hash:
                    hash_passed += 1

                metadata_total += 1
                if source_doc.get("title") and source_doc.get("source") and source_doc.get("sha256"):
                    metadata_passed += 1

                duplicate_id = source_doc.get("duplicate_of")
                if duplicate_id:
                    target_index = next(
                        (idx for idx, value in actual_doc_ids.items() if value == duplicate_id),
                        -1,
                    )
                    predicted_exact.add((dossier["id"], doc_index, target_index))

                for similar_id in source_doc.get("similar_to", []):
                    target_index = next(
                        (idx for idx, value in actual_doc_ids.items() if value == similar_id),
                        -1,
                    )
                    predicted_near.add((dossier["id"], doc_index, target_index))

                pdf_total += 1
                pdf_response = client.get(f"/api/analysis/{payload['id']}/report.pdf")
                if pdf_response.status_code == 200 and pdf_response.content.startswith(b"%PDF"):
                    pdf_passed += 1
                else:
                    errors.append({
                        "dossier": dossier["id"],
                        "document": doc_index,
                        "stage": "pdf",
                        "status": pdf_response.status_code,
                    })

            # A fresh guest must not be able to list this dossier's analyses.
            isolation_total += 1
            with TestClient(app) as fresh_client:
                fresh_rows = fresh_client.get("/api/analysis")
                if fresh_rows.status_code == 200 and fresh_rows.json() == []:
                    isolation_passed += 1
                else:
                    errors.append({"dossier": dossier["id"], "stage": "session_isolation"})

            deletion_total += 1
            deletion = client.delete("/api/session")
            remaining = client.get("/api/analysis")
            if deletion.status_code == 200 and deletion.json().get("deleted") and remaining.json() == []:
                deletion_passed += 1
            else:
                errors.append({"dossier": dossier["id"], "stage": "session_deletion"})

    documents_total = sum(len(item["documents"]) for item in dossiers)
    report = {
        "benchmark": "PERSONA synthetic evaluation v1.0",
        "application_version": VERSION,
        "scope": "Thirty fictional public-administration dossiers; no real persons, locations, operations or sensitive data.",
        "counts": {
            "dossiers": len(dossiers),
            "documents": documents_total,
            "manual_review_pairs": manual_review_pairs,
        },
        "metrics": {
            "candidate_sentence_extraction": prf(expected_claims, predicted_claims),
            "date_mention_extraction": prf(expected_dates, predicted_dates),
            "exact_duplicate_detection": prf(expected_exact, predicted_exact),
            "near_duplicate_detection": prf(expected_near, predicted_near),
            "text_sha256_integrity": {
                "passed": hash_passed,
                "total": hash_total,
                "rate": round(hash_passed / hash_total, 4) if hash_total else 1.0,
                "note": "Hash is calculated over submitted UTF-8 text, not original binary file bytes.",
            },
            "source_metadata_presence": {
                "passed": metadata_passed,
                "total": metadata_total,
                "rate": round(metadata_passed / metadata_total, 4) if metadata_total else 1.0,
            },
            "claim_to_document_id_linkage": {
                "passed": provenance_passed,
                "total": provenance_total,
                "rate": round(provenance_passed / provenance_total, 4) if provenance_total else 1.0,
                "note": "A claim is source-linked only when its basis contains the generated source document ID.",
            },
            "unreviewed_claim_label": {
                "passed": unreviewed_passed,
                "total": unreviewed_total,
                "rate": round(unreviewed_passed / unreviewed_total, 4) if unreviewed_total else 1.0,
            },
            "pdf_generation": {
                "passed": pdf_passed,
                "total": pdf_total,
                "rate": round(pdf_passed / pdf_total, 4) if pdf_total else 1.0,
            },
            "guest_session_isolation": {
                "passed": isolation_passed,
                "total": isolation_total,
                "rate": round(isolation_passed / isolation_total, 4) if isolation_total else 1.0,
            },
            "guest_session_deletion": {
                "passed": deletion_passed,
                "total": deletion_total,
                "rate": round(deletion_passed / deletion_total, 4) if deletion_total else 1.0,
            },
            "analysis_api_requests": {
                "passed": request_passed,
                "total": request_total,
                "rate": round(request_passed / request_total, 4) if request_total else 1.0,
            },
        },
        "not_implemented_and_not_scored": [
            "Automatic contradiction detection or resolution.",
            "Source credibility, authenticity, independence or common-ownership assessment.",
            "Separation of publication date, event date and date of later reporting.",
            "Page/paragraph/character-offset provenance for every extracted claim.",
            "Hashing and preservation of original binary uploads before text extraction.",
            "OCR and visual analysis of scanned documents, images or video.",
            "Persistent storage, immutable audit trail, backups and high-availability operation.",
            "Independent security assessment and protection against DNS rebinding.",
        ],
        "errors": errors,
    }
    return report


def print_summary(report):
    print(report["benchmark"])
    print(f"Dossiers: {report['counts']['dossiers']} | Documents: {report['counts']['documents']}")
    print("")
    for name, metric in report["metrics"].items():
        if "f1" in metric:
            print(
                f"{name}: P={metric['precision']:.3f} "
                f"R={metric['recall']:.3f} F1={metric['f1']:.3f} "
                f"(TP={metric['true_positive']}, FP={metric['false_positive']}, FN={metric['false_negative']})"
            )
        else:
            print(f"{name}: {metric['passed']}/{metric['total']} ({metric['rate']:.1%})")
    print(f"\nManual review pairs requiring human assessment: {report['counts']['manual_review_pairs']}")
    print(f"Execution errors: {len(report['errors'])}")
    print("Capabilities not implemented are listed in the JSON report and are not treated as passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", help="Optional path for a machine-readable JSON report.")
    args = parser.parse_args()
    report = evaluate()
    print_summary(report)
    if args.json_out:
        output = Path(args.json_out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    metrics = report["metrics"]
    gate_names = (
        "candidate_sentence_extraction",
        "date_mention_extraction",
        "exact_duplicate_detection",
        "near_duplicate_detection",
    )
    gate_pass = all(metrics[name]["f1"] >= 0.99 for name in gate_names)
    gate_pass = gate_pass and all(
        metrics[name]["rate"] >= 0.99
        for name in (
            "text_sha256_integrity",
            "pdf_generation",
            "guest_session_isolation",
            "guest_session_deletion",
            "analysis_api_requests",
        )
    )
    if not gate_pass or report["errors"]:
        raise SystemExit("Synthetic benchmark gate failed. Inspect the metrics and errors above.")
    print("\nSynthetic benchmark gate: PASS")


if __name__ == "__main__":
    main()
