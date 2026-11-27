from datetime import date
from fastapi import HTTPException
from ..models import CartItem, Coupon, Order

STEPS = ["Pending", "Confirmed", "Preparing", "Out for Delivery", "Delivered"]


def basket(db, user_id, code=""):
    rows = db.query(CartItem).filter_by(user_id=user_id).order_by(CartItem.id).all()
    subtotal = sum(r.food.price * r.quantity for r in rows)
    delivery = 3500 if 0 < subtotal < 49900 else 0
    coupon = None
    if code.strip():
        coupon = (
            db.query(Coupon).filter_by(code=code.strip().upper(), active=True).first()
        )
        if not coupon or coupon.expires < date.today():
            raise HTTPException(422, "Coupon is invalid or expired.")
        if subtotal < coupon.minimum:
            raise HTTPException(422, f"Minimum subtotal is ₹{coupon.minimum / 100:g}.")
    discount = subtotal * coupon.percent // 100 if coupon else 0
    return (
        rows,
        coupon,
        {
            "subtotal": subtotal,
            "delivery": delivery,
            "discount": discount,
            "total": subtotal + delivery - discount,
        },
    )


def owned(db, oid, user_id=None):
    query = db.query(Order).filter_by(id=oid)
    if user_id is not None:
        query = query.filter_by(user_id=user_id)
    order = query.with_for_update().first()
    if not order:
        raise HTTPException(404, "Order not found.")
    return order


def cancellable(order):
    return (
        order.status == "Pending"
        and not order.payment.gateway_order
        and order.payment.status != "Paid"
    )


def view(order):
    return {
        **{
            k: getattr(order, k)
            for k in (
                "id",
                "status",
                "created",
                "recipient",
                "phone",
                "address",
                "subtotal",
                "delivery",
                "discount",
                "total",
            )
        },
        "coupon": order.usage.code if order.usage else None,
        "method": order.payment.method,
        "payment_status": order.payment.status,
        "cancellable": cancellable(order),
        "items": [
            {k: getattr(i, k) for k in ("food_id", "name", "quantity", "unit_price")}
            for i in order.items
        ],
    }


def transition(order, target):
    if target == "Cancelled" and cancellable(order):
        order.status = target
        order.payment.status = "Voided"
        return
    if order.status not in STEPS[:-1] or target != STEPS[STEPS.index(order.status) + 1]:
        raise HTTPException(409, "That status change is unavailable.")
    if order.payment.method == "razorpay" and order.payment.status != "Paid":
        raise HTTPException(409, "Payment must be captured first.")
    order.status = target
    if target == "Delivered" and order.payment.method == "cod":
        order.payment.status = "Paid"
