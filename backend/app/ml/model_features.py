"""Shared, deterministic features for training, evaluation and inference.

No outcome or post-investigation information is used. Unknown channels have
both card-presence indicators unset; never infer a label from a risk score.
"""
import math


def model_features(transaction):
    amount = float(transaction.amount)
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("A positive finite transaction amount is required")
    timestamp = transaction.transaction_timestamp
    tx_type = transaction.transaction_type
    category = transaction.merchant_category
    channel = transaction.channel
    return {
        "hour_of_day": timestamp.hour,
        "day_of_week": timestamp.weekday(),
        "is_weekend": int(timestamp.weekday() >= 5),
        "amount": amount,
        "amount_log": math.log1p(amount),
        "type_purchase": int(tx_type in {"purchase", "card_payment"}),
        "type_withdrawal": int(tx_type == "withdrawal"),
        "type_transfer": int(tx_type in {"transfer", "international_transfer"}),
        "category_retail": int(category == "retail"),
        "category_online": int(category == "online"),
        "category_travel": int(category == "travel"),
        "card_present": int(channel == "card_present"),
        "card_not_present": int(channel == "card_not_present"),
    }
