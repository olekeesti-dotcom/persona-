from evaluation.benchmark import build_benchmark
from main import claims_from, dates


def test_benchmark_has_thirty_synthetic_dossiers():
    dossiers = build_benchmark()
    assert len(dossiers) == 30
    assert all(len(item["documents"]) == 4 for item in dossiers)
    assert sum(len(item["documents"]) for item in dossiers) == 120


def test_gold_annotations_match_deterministic_extractors():
    for dossier in build_benchmark():
        for document in dossier["documents"]:
            assert [item["text"] for item in claims_from(document["text"])] == document["expected_claims"]
            assert dates(document["text"]) == document["expected_dates"]


def test_benchmark_has_expected_duplicate_and_review_pairs():
    for dossier in build_benchmark():
        docs = dossier["documents"]
        assert docs[1]["expected_exact_duplicate_of"] == 0
        assert docs[2]["expected_near_duplicate_of"] == [0, 1]
        assert dossier["manual_review_pairs"] == [[0, 3]]


def test_benchmark_is_deterministic():
    assert build_benchmark() == build_benchmark()
