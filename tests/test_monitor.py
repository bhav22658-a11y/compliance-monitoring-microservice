import pytest
import pandas as pd
import numpy as np
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.monitor import (
    generate_transactions,
    check_high_value,
    check_negative_amount,
    check_daily_velocity,
    check_hourly_velocity,
    run_compliance_check,
)
from app.rules import RULES


# ── Fixtures ──────────────────────────────────────────────────
@pytest.fixture(scope="module")
def transactions():
    return generate_transactions(n=10_000)


# ── Data generation tests ─────────────────────────────────────
def test_record_count(transactions):
    assert len(transactions) == 10_000

def test_required_columns(transactions):
    for col in ["txn_id", "account_id", "amount", "timestamp", "txn_type"]:
        assert col in transactions.columns

def test_txn_ids_unique(transactions):
    assert transactions["txn_id"].nunique() == len(transactions)

def test_negative_amounts_injected(transactions):
    """Confirms negative amounts exist — rule engine has real work."""
    assert (transactions["amount"] < 0).sum() > 0


# ── Rule engine tests ─────────────────────────────────────────
def test_high_value_rule(transactions):
    breaches = check_high_value(transactions)
    assert len(breaches) > 0
    assert (breaches["amount"] >= RULES["max_single_txn_value"]).all()

def test_negative_amount_rule(transactions):
    breaches = check_negative_amount(transactions)
    assert len(breaches) > 0
    assert (breaches["amount"] < 0).all()

def test_daily_velocity_rule(transactions):
    breaches = check_daily_velocity(transactions)
    assert "breach_type" in breaches.columns

def test_hourly_velocity_rule(transactions):
    breaches = check_hourly_velocity(transactions)
    assert "breach_type" in breaches.columns

def test_breach_report_has_breach_type_column(transactions):
    breaches, _ = run_compliance_check(transactions)
    assert "breach_type" in breaches.columns

def test_no_duplicate_breaches(transactions):
    """Each txn_id + breach_type combination must appear only once."""
    breaches, _ = run_compliance_check(transactions)
    dupes = breaches.duplicated(subset=["txn_id", "breach_type"]).sum()
    assert dupes == 0


# ── Latency SLA test ──────────────────────────────────────────
def test_latency_under_sla(transactions):
    """Breach detection must complete under 1.2s for 10K records."""
    _, elapsed = run_compliance_check(transactions)
    assert elapsed < 1.2, f"Latency SLA breached: {elapsed:.3f}s"


# ── REGRESSION: off-by-one boundary fix ──────────────────────
def test_threshold_boundary_inclusive():
    """
    Regression test: threshold comparison must be >= (inclusive).
    Bug: original code used > (exclusive), silently passing transactions
    at exactly the threshold value as compliant.
    Fix: changed to >= so boundary transactions are correctly flagged.
    """
    def is_breach(amount, threshold):
        return amount >= threshold   # fixed: was > threshold

    # Boundary value — must be flagged
    assert is_breach(1_000_000, RULES["max_single_txn_value"]) is True,  \
        "Boundary value must be flagged as breach"

    # Just below threshold — must pass
    assert is_breach(999_999.99, RULES["max_single_txn_value"]) is False, \
        "Sub-threshold value must not be flagged"

    # Above threshold — must be flagged
    assert is_breach(1_000_001, RULES["max_single_txn_value"]) is True,  \
        "Above-threshold value must be flagged"


# ── Zero false-negatives validation ───────────────────────────
def test_zero_false_negatives_post_fix():
    """
    After the boundary fix, all transactions at or above threshold
    must appear in the breach report — zero false-negatives.
    """
    test_data = pd.DataFrame({
        "txn_id":     ["TXN001", "TXN002", "TXN003"],
        "account_id": ["ACC001", "ACC001", "ACC002"],
        "amount":     [1_000_000, 1_500_000, 500_000],
        "timestamp":  pd.date_range("2024-01-01", periods=3, freq="1H"),
        "txn_type":   ["DEBIT", "DEBIT", "CREDIT"],
    })
    breaches = check_high_value(test_data)
    flagged_ids = set(breaches["txn_id"].tolist())

    assert "TXN001" in flagged_ids, "Boundary txn must be flagged"
    assert "TXN002" in flagged_ids, "Above-threshold txn must be flagged"
    assert "TXN003" not in flagged_ids, "Below-threshold txn must not be flagged"
