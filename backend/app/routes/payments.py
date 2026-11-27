import os
from fastapi import APIRouter, Depends, HTTPException
from ..auth import authenticated
from ..db import database
from ..schemas import Proof
from ..services import gateway
from ..services.orders import owned, view

router = APIRouter(tags=["Payments"])


@router.get("/payments/config")
def config():
    return {"online": bool(gateway.configured())}


def payable(db, oid, user):
    order = owned(db, oid, user.id)
    if order.payment.method != "razorpay" or order.status == "Cancelled":
        raise HTTPException(409, "Order cannot be paid online.")
    return order


@router.post("/payments/{oid}/intent")
def intent(oid: int, user=Depends(authenticated), db=Depends(database)):
    order = payable(db, oid, user)
    if order.payment.status == "Paid":
        raise HTTPException(409, "Order already paid.")
    if not order.payment.gateway_order:
        result = gateway.call(
            "POST",
            "orders",
            {"amount": order.total, "currency": "INR", "receipt": f"leaf-{order.id}"},
        )
        order.payment.gateway_order = result["id"]
        db.commit()
    return {
        "key": os.environ["RAZORPAY_KEY_ID"],
        "order_id": order.payment.gateway_order,
        "amount": order.total,
        "currency": "INR",
    }


@router.post("/payments/{oid}/verify")
def verify(oid: int, data: Proof, user=Depends(authenticated), db=Depends(database)):
    order = payable(db, oid, user)
    if not order.payment.gateway_order or not gateway.valid_signature(
        order.payment.gateway_order, data.payment_id, data.signature
    ):
        raise HTTPException(400, "Payment signature is invalid.")
    record = gateway.call("GET", "payments/" + data.payment_id)
    if not gateway.captured(record, order):
        raise HTTPException(409, "Capture is pending or the payment does not match.")
    order.payment.gateway_payment = data.payment_id
    order.payment.status = "Paid"
    db.commit()
    return view(order)


@router.post("/payments/{oid}/refresh")
def refresh(oid: int, user=Depends(authenticated), db=Depends(database)):
    order = payable(db, oid, user)
    if order.payment.gateway_order and order.payment.status != "Paid":
        records = gateway.call("GET", f"orders/{order.payment.gateway_order}/payments")
        for record in records.get("items", []):
            if gateway.captured(record, order):
                order.payment.gateway_payment = record["id"]
                order.payment.status = "Paid"
                db.commit()
                break
    return view(order)
