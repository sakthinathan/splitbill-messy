import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_stores_an_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    assert response.json()["payer"] == "Asha"


def test_settlement_uses_whole_rupees_and_group_order(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )
    assert response.status_code == 201
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.status_code == 200
    assert settlement.json()["transfers"] == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_omitted_participants_use_full_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev", "Rhea"]},
    )
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "60.00", "description": "cab"},
    )
    assert response.status_code == 201
    assert response.json()["participants"] == ["Asha", "Dev", "Rhea"]


def test_missing_group_unknown_payer_and_bad_amount(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    missing = client.get("/groups/999/settlement")
    assert missing.status_code == 404

    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    unknown = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Nobody", "amount": "10.00", "description": "cab"},
    )
    assert unknown.status_code in (400, 422)
    bad = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "not-money", "description": "cab"},
    )
    assert bad.status_code in (400, 422)


def test_summary_missing_group_and_empty_participant_list(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    assert client.get("/groups/999/summary").status_code == 404
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha"]},
    )
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "cab",
              "participants": []},
    )
    assert response.status_code in (400, 422)

    summary = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "cab"},
    )
    assert summary.status_code == 201
    settled = client.get(f"/groups/{group_id}/summary")
    assert settled.status_code == 200

    missing_expense = client.post(
        "/groups/999/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "cab"},
    )
    assert missing_expense.status_code == 404
