from fastapi.testclient import TestClient
from main import app, CASES, claims_from, dates

client = TestClient(app)

def test_health():
    r = client.get("/healthz")
    assert r.status_code == 200 and r.json()["status"] == "ok"

def test_three_synthetic_cases():
    r = client.get("/api/cases")
    assert r.status_code == 200
    assert len(r.json()) >= 3
    assert all(x["synthetic"] for x in r.json())

def test_demo_contains_relationships():
    r = client.get("/api/cases/harbor")
    assert r.status_code == 200
    assert any(x["type"] == "contradicts" for x in r.json()["edges"])
    assert any(x["type"] == "duplicate" for x in r.json()["edges"])

def test_text_requires_consent():
    r = client.post("/api/analyze/text", json={"text":"This is a long enough sentence to become a candidate claim.","consent":False})
    assert r.status_code == 400

def test_text_analysis_and_pdf():
    text = "The committee met on 2026-02-14. This report describes a procurement decision that requires further review."
    r = client.post("/api/analyze/text", json={"text":text,"title":"Test memo","consent":True})
    assert r.status_code == 200
    rid = r.json()["id"]
    assert r.json()["documents"][0]["sha256"]
    assert r.json()["claims"]
    pdf = client.get("/api/analysis/"+rid+"/report.pdf")
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"

def test_invalid_upload_type():
    r = client.post("/api/analyze/upload", data={"consent":"true"}, files={"file":("test.exe",b"x","application/octet-stream")})
    assert r.status_code == 415

def test_session_delete():
    r = client.post("/api/analyze/text", json={"text":"A long enough sentence for a test of session deletion endpoint.","consent":True})
    assert r.status_code == 200
    sid = r.json()["id"]
    delete = client.delete("/api/session")
    assert delete.status_code == 200
    assert client.get("/api/analysis/"+sid).status_code == 404

def test_deterministic_helpers():
    assert dates("on 2026-03-04 and 2026-03-04") == ["2026-03-04"]
    assert len(claims_from("A sentence with enough characters to make a candidate analytical statement.")) == 1

def test_dashboard():
    r = client.get("/")
    assert r.status_code == 200 and "PERSONA" in r.text

def test_unknown_case():
    assert client.get("/api/cases/not-found").status_code == 404


def test_simple_russian_operator_interface():
    response = client.get("/")
    assert response.status_code == 200
    page = response.text
    assert 'lang="ru"' in page
    assert "Что нужно проверить?" in page
    assert "НАЙТИ И ПРОВЕРИТЬ" in page
    assert "Прикрепить документы" in page
    assert "Искать в интернете" in page
    assert "Прикрепить документы" in page

def test_batch_upload_requires_consent():
    r = client.post("/api/analyze/uploads", data={"consent":"false"})
    assert r.status_code in (400, 422)

def test_public_search_rejects_short_query():
    r = client.get("/api/search?q=ab")
    assert r.status_code == 400
