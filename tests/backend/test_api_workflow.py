from fastapi.testclient import TestClient

from app.main import create_app


def test_end_to_end_sample_ingest_and_exports():
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        r = client.post("/api/ingestion/ingest-sample")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["detection"]["createdIssues"] > 0

        r = client.get("/api/issues")
        assert r.status_code == 200
        issues = r.json()["items"]
        assert len(issues) > 0
        issue_id = issues[0]["id"]

        r = client.get(f"/api/issues/{issue_id}")
        assert r.status_code == 200
        detail = r.json()
        assert "evidence" in detail
        assert "suggestions" in detail

        # Review flow (internal only; does not write to ERP)
        r = client.post(f"/api/issues/{issue_id}/review", json={"decision": "approve", "comment": "Reviewed"})
        assert r.status_code == 200

        # Exports should stream
        r = client.post("/api/exports/audit.csv")
        assert r.status_code == 200
        assert "text/csv" in r.headers.get("content-type", "")

        r = client.post("/api/exports/audit.pdf")
        assert r.status_code == 200
        assert "application/pdf" in r.headers.get("content-type", "")
