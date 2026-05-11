# ── Compliance Rule Definitions ───────────────────────────────
# Configurable RBI/SEBI-style thresholds
# Change values here without touching core engine logic

RULES = {
    "max_single_txn_value": 1_000_000,   # ₹10,00,000
    "max_daily_txn_count":  50,           # per account per day
    "max_hourly_velocity":  20,           # transactions per hour per account
    "min_txn_amount":       0,            # negative amounts always flagged
}

BREACH_LABELS = {
    "max_single_txn_value": "HIGH_VALUE_TRANSACTION",
    "max_daily_txn_count":  "DAILY_LIMIT_EXCEEDED",
    "max_hourly_velocity":  "VELOCITY_BREACH",
    "min_txn_amount":       "NEGATIVE_AMOUNT",
}
