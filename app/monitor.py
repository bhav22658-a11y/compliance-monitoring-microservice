import pandas as pd
import numpy as np
import time
import os
from app.rules import RULES, BREACH_LABELS


# ── Data Generator ─────────────────────────────────────────────
def generate_transactions(n=10_000):
    """Generate synthetic financial transactions for compliance testing."""
    np.random.seed(42)
    accounts = [f"ACC{str(i).zfill(5)}" for i in range(500)]

    df = pd.DataFrame({
        "txn_id":      [f"TXN{str(i).zfill(7)}" for i in range(n)],
        "account_id":  np.random.choice(accounts, n),
        "amount":      np.random.uniform(100, 1_500_000, n).round(2),
        "timestamp":   pd.date_range("2024-01-01", periods=n, freq="1min"),
        "txn_type":    np.random.choice(["DEBIT", "CREDIT"], n),
    })

    # Inject negative amounts (breach scenario)
    neg_idx = np.random.choice(df.index, 30, replace=False)
    df.loc[neg_idx, "amount"] = -abs(df.loc[neg_idx, "amount"])

    return df


# ── Rule Engine ────────────────────────────────────────────────
def check_high_value(df):
    """Flag transactions exceeding single transaction threshold."""
    # FIX: uses >= (inclusive) not > — regression test covers this boundary
    return df[df["amount"] >= RULES["max_single_txn_value"]].assign(
        breach_type=BREACH_LABELS["max_single_txn_value"]
    )


def check_negative_amount(df):
    """Flag transactions with negative amounts."""
    return df[df["amount"] < RULES["min_txn_amount"]].assign(
        breach_type=BREACH_LABELS["min_txn_amount"]
    )


def check_daily_velocity(df):
    """Flag accounts exceeding daily transaction count limit."""
    df["date"] = df["timestamp"].dt.date
    daily_counts = df.groupby(["account_id", "date"]).size().reset_index(name="daily_count")
    breached = daily_counts[daily_counts["daily_count"] >= RULES["max_daily_txn_count"]]
    flagged = df.merge(breached[["account_id", "date"]], on=["account_id", "date"])
    return flagged.assign(breach_type=BREACH_LABELS["max_daily_txn_count"])


def check_hourly_velocity(df):
    """Flag accounts exceeding hourly transaction velocity."""
    df["hour"] = df["timestamp"].dt.floor("H")
    hourly_counts = df.groupby(["account_id", "hour"]).size().reset_index(name="hourly_count")
    breached = hourly_counts[hourly_counts["hourly_count"] >= RULES["max_hourly_velocity"]]
    flagged = df.merge(breached[["account_id", "hour"]], on=["account_id", "hour"])
    return flagged.assign(breach_type=BREACH_LABELS["max_hourly_velocity"])


# ── Main Pipeline ──────────────────────────────────────────────
def run_compliance_check(df):
    """Run all compliance rules and return consolidated breach report."""
    start = time.time()

    breaches = pd.concat([
        check_high_value(df),
        check_negative_amount(df),
        check_daily_velocity(df),
        check_hourly_velocity(df),
    ], ignore_index=True)

    # Deduplicate — one transaction can trigger multiple rules
    breaches = breaches.drop_duplicates(subset=["txn_id", "breach_type"])

    elapsed = time.time() - start

    print(f"Processed {len(df):,} transactions in {elapsed:.3f}s")
    print(f"Total breaches detected: {len(breaches):,}")
    print(f"\nBreaches by type:\n{breaches['breach_type'].value_counts().to_string()}")

    return breaches, elapsed


# ── Save breach report ─────────────────────────────────────────
def save_breach_report(breaches):
    os.makedirs("data", exist_ok=True)
    path = "data/breach_report.csv"
    breaches.to_csv(path, index=False)
    print(f"\nBreach report saved → {path}")


if __name__ == "__main__":
    print("Generating synthetic transactions...")
    df = generate_transactions(n=10_000)

    print(f"\nRunning compliance checks on {len(df):,} transactions...")
    breaches, elapsed = run_compliance_check(df)

    assert elapsed < 1.2, f"Latency breach: {elapsed:.3f}s exceeded 1.2s SLA"
    print(f"\n✓ Latency SLA passed: {elapsed:.3f}s < 1.2s")

    save_breach_report(breaches)
