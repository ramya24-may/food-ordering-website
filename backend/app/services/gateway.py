import hashlib
import hmac
import os
import httpx
from fastapi import HTTPException


def configured():
    return os.getenv("RAZORPAY_KEY_ID", "").startswith("rzp_test_") and bool(
        os.getenv("RAZORPAY_KEY_SECRET")
    )


def call(method, path, payload=None):
    if not configured():
        raise HTTPException(503, "Set Razorpay test credentials first.")
    try:
        response = httpx.request(
            method,
            "https://api.razorpay.com/v1/" + path,
            json=payload,
            timeout=12,
            auth=(os.environ["RAZORPAY_KEY_ID"], os.environ["RAZORPAY_KEY_SECRET"]),
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(
            502, "Payment provider unavailable. Retry from your orders."
        ) from exc


def valid_signature(order_id, payment_id, signature):
    digest = hmac.new(
        os.environ["RAZORPAY_KEY_SECRET"].encode(),
        f"{order_id}|{payment_id}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(signature, digest)


def captured(payment, order):
    return (
        payment.get("order_id") == order.payment.gateway_order
        and payment.get("amount") == order.total
        and payment.get("currency") == "INR"
        and payment.get("status") == "captured"
    )
