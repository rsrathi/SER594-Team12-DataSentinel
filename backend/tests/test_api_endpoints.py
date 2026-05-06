from io import BytesIO


def _csv_file():
    return {"file": ("quality.csv", b"name,value\nalpha,1\nbeta,\n", "text/csv")}


def test_upload_dataset_and_list_datasets(auth_client, monkeypatch):
    client, headers, _ = auth_client
    monkeypatch.setattr("app.routers.datasets.index_dataset_schema", lambda *args, **kwargs: None)

    upload = client.post("/datasets/upload", headers=headers, files=_csv_file())

    assert upload.status_code == 201
    uploaded = upload.json()
    assert uploaded["filename"] == "quality.csv"
    assert uploaded["row_count"] == 2
    assert uploaded["schema"][0]["name"] == "name"

    listed = client.get("/datasets", headers=headers)
    assert listed.status_code == 200
    assert any(dataset["id"] == uploaded["id"] for dataset in listed.json())


def test_upload_rejects_unsupported_file_type(auth_client):
    client, headers, _ = auth_client

    response = client.post(
        "/datasets/upload",
        headers=headers,
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


def test_query_dataset_writes_audit_log(auth_client, monkeypatch):
    client, headers, _ = auth_client
    monkeypatch.setattr("app.routers.datasets.index_dataset_schema", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        "app.routers.datasets.query_llm",
        lambda system_prompt, question: {
            "sql": "SELECT name, value FROM df ORDER BY name",
            "summary": "Returns uploaded rows.",
        },
    )
    dataset_id = client.post("/datasets/upload", headers=headers, files=_csv_file()).json()["id"]

    query = client.post(
        "/datasets/query",
        headers=headers,
        json={"dataset_id": dataset_id, "question": "show null count per column"},
    )

    assert query.status_code == 200
    assert query.json()["rows"]
    assert "anomaly_count" in query.json()
    assert "flagged_columns" in query.json()
    assert "anomaly_summary" in query.json()
    assert "anomaly_details" in query.json()

    audit_log = client.get("/audit-log", headers=headers)
    assert audit_log.status_code == 200
    first_entry = audit_log.json()[0]
    assert first_entry["dataset_id"] == dataset_id
    assert first_entry["question"] == "show null count per column"
    assert first_entry["row_count_returned"] == 2


def test_audit_log_export_downloads_xlsx_and_pdf(auth_client):
    client, headers, _ = auth_client

    xlsx = client.get("/audit-log/export?format=xlsx", headers=headers)
    pdf = client.get("/audit-log/export?format=pdf", headers=headers)

    assert xlsx.status_code == 200
    assert xlsx.content.startswith(b"PK")
    assert "audit-log-" in xlsx.headers["content-disposition"]

    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert "audit-log-" in pdf.headers["content-disposition"]


def test_protected_dataset_endpoint_requires_auth(isolated_client):
    response = isolated_client.get("/datasets")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_validate_schema_endpoint_aligned_and_mismatch(auth_client, monkeypatch):
    client, headers, _ = auth_client
    monkeypatch.setattr("app.routers.datasets.index_dataset_schema", lambda *args, **kwargs: None)

    dataset_id = client.post("/datasets/upload", headers=headers, files=_csv_file()).json()["id"]

    ok = client.post(
        f"/datasets/{dataset_id}/schema/validate",
        headers=headers,
        json={"expected_schema": [{"name": "name"}, {"name": "value"}]},
    )
    assert ok.status_code == 200
    payload = ok.json()
    assert payload["aligned"] is True
    assert payload["dataset_id"] == dataset_id
    assert not payload["missing_columns"]
    assert not payload["extra_columns"]

    bad = client.post(
        f"/datasets/{dataset_id}/schema/validate",
        headers=headers,
        json={"expected_schema": [{"name": "name"}, {"name": "missing_col"}]},
    )
    assert bad.status_code == 200
    body = bad.json()
    assert body["aligned"] is False
    assert "missing_col" in body["missing_columns"]
    assert any("missing" in m.lower() for m in body["messages"])
