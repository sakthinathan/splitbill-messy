import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_creates_a_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Friday dinner"


def test_rejects_blank_name_and_stores_apostrophe(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    blank = client.post("/groups", json={"name": " ", "participants": ["Asha"]})
    assert blank.status_code in (400, 422)

    apostrophe = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["O'Brien", "Asha"]},
    )
    assert apostrophe.status_code == 201
    assert apostrophe.json()["participants"] == ["O'Brien", "Asha"]


def test_read_group_and_reject_invalid_payload(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    assert client.get(f"/groups/{group_id}").json()["name"] == "Trip"
    assert client.get("/groups/999").status_code == 404

    invalid = client.post("/groups", json=["not", "a", "group"])
    assert invalid.status_code in (400, 422)
