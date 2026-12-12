import pytest

from app.config import currency_label, database_path
from app.currency_utils import as_money, round_rupees, to_float
from app.exceptions import swallow
from app.models import (
    expense_payload,
    group_payload,
    transfer_payload,
)
from app.notifications import format_summary
from app.routes_expenses import (
    _check_amount,
    _check_description,
    _check_expense,
    _check_participants,
    _check_payer,
)
from app.routes_groups import _require_name
from app.settlement_engine import balances_for, settle


def test_config_defaults_and_overrides(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("DB_PATH", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    monkeypatch.delenv("CURRENCY", raising=False)
    assert database_path() == "splitbill.db"
    assert currency_label() == "Rs"

    monkeypatch.setenv("SPLITBILL_DB", "custom.db")
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    assert database_path() == "custom.db"
    assert currency_label() == "INR"


def test_config_db_and_currency_fallbacks(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.setenv("DB_PATH", "fallback.db")
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    monkeypatch.setenv("CURRENCY", "Rs")
    assert database_path() == "fallback.db"
    assert currency_label() == "Rs"


@pytest.mark.parametrize("bad", [None, 10, "", "10", "10.0", "10.abc", "-1.00"])
def test_currency_rejects_invalid_amounts(bad):
    with pytest.raises(ValueError):
        to_float(bad)


def test_currency_formatting():
    assert round_rupees("10.50") == 10.5
    assert as_money("10.50") == "10.50"
    assert as_money(10) == "10.00"
    assert round_rupees(10) == 10
    with pytest.raises(ValueError):
        round_rupees("bad")


def test_payload_models():
    assert group_payload(1, "Trip", ["Asha"])["participants"] == ["Asha"]
    assert expense_payload(2, "Asha", "10.00", "cab", ["Asha"])[
        "amount"
    ] == "10.00"
    assert transfer_payload("Asha", "Dev", "10.00")["to"] == "Dev"


def test_notifications():
    assert format_summary("Trip", []) == "Trip is settled"
    summary = format_summary(
        "Trip",
        [{"from": "Asha", "to": "Dev", "amount": "10.00"}],
    )
    assert "Asha pays Dev" in summary


def test_exception_decorator_handles_errors():
    @swallow
    def lookup_error():
        raise LookupError("missing")

    @swallow
    def value_error():
        raise ValueError("bad")

    @swallow
    def unexpected_error():
        raise RuntimeError("boom")

    assert lookup_error().status_code == 404
    assert value_error().status_code == 422
    assert unexpected_error().status_code == 500


def test_expense_validation_helpers():
    members = ["Asha", "Dev"]
    assert _check_payer({"payer": " Asha "}, members) == "Asha"
    assert _check_amount({"amount": "10.50"}) == 10.5
    assert _check_description({"description": " cab "}) == "cab"
    assert _check_participants({"participants": None}, members) == members
    assert _check_participants({"participants": ["Asha"]}, members) == ["Asha"]
    with pytest.raises(ValueError):
        _check_amount({"amount": "0.00"})
    with pytest.raises(ValueError):
        _check_participants({"participants": "Asha"}, members)

    invalid_payloads = [
        None,
        {},
        {"payer": "Asha", "amount": "10.00", "description": "cab",
         "participants": []},
        {"payer": "Asha", "amount": "10.00", "description": 7},
        {"payer": "Asha", "amount": "10.00", "description": "cab",
         "participants": ["Nobody"]},
        {"payer": "Asha", "amount": "10.00", "description": "cab",
         "participants": ["Asha", "Asha"]},
        {"payer": "Nobody", "amount": "10.00", "description": "cab"},
        {"payer": "Asha", "amount": "0.00", "description": "cab"},
    ]
    for payload in invalid_payloads:
        with pytest.raises(ValueError):
            _check_expense(payload, members)


def test_group_validation_helpers():
    assert _require_name(
        {"name": " Dinner ", "participants": [" Asha ", "O'Brien"]}
    ) == ("Dinner", ["Asha", "O'Brien"])

    invalid_payloads = [
        None,
        {},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": [" "]},
        {"name": "Trip", "participants": ["Asha", "Asha"]},
    ]
    for payload in invalid_payloads:
        with pytest.raises(ValueError):
            _require_name(payload)


def test_decimal_split_and_self_payment():
    decimal_expense = [{
        "payer": "Asha",
        "amount": "10.50",
        "participants": ["Asha", "Dev"],
    }]
    balances = balances_for(decimal_expense, ["Asha", "Dev"])
    assert balances == {"Asha": 5.25, "Dev": -5.25}
    assert settle(decimal_expense, ["Asha", "Dev"]) == [
        {"from": "Dev", "to": "Asha", "amount": "5.25"}
    ]

    self_expense = [{
        "payer": "Asha",
        "amount": "10.00",
        "participants": ["Asha"],
    }]
    assert settle(self_expense, ["Asha"]) == []
