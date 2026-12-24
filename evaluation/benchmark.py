"""Deterministic synthetic benchmark fixtures for PERSONA.

All names, records and events are fictional. The cases model ordinary public
administrative records, not military operations or real-world incidents.
"""
from datetime import date, timedelta

CATEGORIES = (
    "municipal library maintenance",
    "public water sampling",
    "transit fleet maintenance",
    "public procurement delivery",
    "municipal archive digitization",
    "public building inspection",
)


def build_benchmark():
    """Return 30 deterministic dossiers with sentence-level gold labels."""
    dossiers = []
    start = date(2026, 1, 5)

    for number in range(1, 31):
        category = CATEGORIES[(number - 1) % len(CATEGORIES)]
        event_date = start + timedelta(days=(number - 1) * 2)
        followup_date = event_date + timedelta(days=3)
        subject = f"Northbridge Borough {category}"
        batch = f"batch {number:02d}"
        reference = f"NB-{number:03d}"

        primary = (
            f"The public bulletin records that the {subject} review for {batch} "
            f"was completed on {event_date.isoformat()}."
        )
        near_copy = primary.replace("records that", "states that")
        followup_claim = (
            f"The independent follow-up register states that the {subject} "
            f"review for {batch} remained pending on {followup_date.isoformat()}."
        )
        reference_claim = (
            f"The register identifies administrative reference {reference}."
        )

        dossiers.append({
            "id": f"NB-{number:03d}",
            "title": f"Synthetic public-record review {number:02d}",
            "category": category,
            "manual_review_pairs": [[0, 3]],
            "documents": [
                {
                    "title": "Primary public bulletin",
                    "source": "Synthetic municipal bulletin",
                    "text": primary,
                    "expected_claims": [primary],
                    "expected_dates": [event_date.isoformat()],
                    "expected_exact_duplicate_of": None,
                    "expected_near_duplicate_of": [],
                },
                {
                    "title": "Reposted bulletin copy",
                    "source": "Synthetic repost",
                    "text": primary,
                    "expected_claims": [primary],
                    "expected_dates": [event_date.isoformat()],
                    "expected_exact_duplicate_of": 0,
                    "expected_near_duplicate_of": [],
                },
                {
                    "title": "Syndicated bulletin paraphrase",
                    "source": "Synthetic syndicated excerpt",
                    "text": near_copy,
                    "expected_claims": [near_copy],
                    "expected_dates": [event_date.isoformat()],
                    "expected_exact_duplicate_of": None,
                    "expected_near_duplicate_of": [0, 1],
                },
                {
                    "title": "Independent follow-up register",
                    "source": "Synthetic follow-up register",
                    "text": followup_claim + "\n" + reference_claim,
                    "expected_claims": [followup_claim, reference_claim],
                    "expected_dates": [followup_date.isoformat()],
                    "expected_exact_duplicate_of": None,
                    "expected_near_duplicate_of": [],
                },
            ],
        })

    return dossiers
