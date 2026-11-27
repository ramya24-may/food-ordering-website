from fastapi import APIRouter, Depends, HTTPException, Query
from ..auth import authenticated, lock_user
from ..db import database
from ..models import CartItem, Food, Order, OrderItem, CouponUsage, Payment
from ..schemas import Checkout, Quantity
from ..services.orders import basket, owned, view, transition
from ..services.gateway import configured

router = APIRouter(tags=["Cart and orders"])


@router.get("/cart")
def cart(
    coupon: str = Query("", max_length=32),
    user=Depends(authenticated),
    db=Depends(database),
):
    rows, _, totals = basket(db, user.id, coupon)
    return {
        **totals,
        "items": [
            {
                "food_id": r.food_id,
                "name": r.food.name,
                "image": r.food.image,
                "price": r.food.price,
                "quantity": r.quantity,
                "available": r.food.available and not r.food.archived,
            }
            for r in rows
        ],
    }


@router.put("/cart/{key}")
def quantity(
    key: int, data: Quantity, user=Depends(authenticated), db=Depends(database)
):
    lock_user(db, user)
    food = db.get(Food, key)
    if data.quantity and (not food or food.archived or not food.available):
        raise HTTPException(409, "Dish is unavailable.")
    row = db.query(CartItem).filter_by(user_id=user.id, food_id=key).first()
    if data.quantity:
        if not row:
            row = CartItem(user_id=user.id, food_id=key)
        row.quantity = data.quantity
        db.add(row)
    elif row:
        db.delete(row)
    db.commit()
    return cart("", user, db)


@router.post("/orders", status_code=201)
def checkout(data: Checkout, user=Depends(authenticated), db=Depends(database)):
    lock_user(db, user)
    prior = (
        db.query(Order).filter_by(user_id=user.id, request_key=data.request_key).first()
    )
    if prior:
        return view(prior)
    if data.method == "razorpay" and not configured():
        raise HTTPException(503, "Online payment is not configured.")
    rows, coupon, totals = basket(db, user.id, data.coupon)
    if not rows:
        raise HTTPException(409, "Your bag is empty.")
    if any(r.food.archived or not r.food.available for r in rows):
        raise HTTPException(409, "Remove unavailable dishes first.")
    order = Order(
        user_id=user.id,
        status="Pending",
        **data.model_dump(exclude={"method", "coupon"}),
        **totals,
    )
    order.payment = Payment(
        method=data.method, status="Due" if data.method == "cod" else "Awaiting"
    )
    for r in rows:
        order.items.append(
            OrderItem(
                food_id=r.food_id,
                name=r.food.name,
                unit_price=r.food.price,
                quantity=r.quantity,
            )
        )
        db.delete(r)
    if coupon:
        order.usage = CouponUsage(coupon_id=coupon.id, code=coupon.code)
    db.add(order)
    db.commit()
    return view(order)


@router.get("/orders")
def orders(
    page: int = Query(1, ge=1), user=Depends(authenticated), db=Depends(database)
):
    q = db.query(Order).filter_by(user_id=user.id)
    return {
        "total": q.count(),
        "items": [
            view(o)
            for o in q.order_by(Order.id.desc()).offset((page - 1) * 10).limit(10)
        ],
    }


@router.post("/orders/{oid}/cancel")
def cancel(oid: int, user=Depends(authenticated), db=Depends(database)):
    order = owned(db, oid, user.id)
    transition(order, "Cancelled")
    db.commit()
    return view(order)


@router.post("/orders/{oid}/reorder")
def reorder(oid: int, user=Depends(authenticated), db=Depends(database)):
    lock_user(db, user)
    order = owned(db, oid, user.id)
    for item in order.items:
        food = db.get(Food, item.food_id)
        if food.archived or not food.available:
            raise HTTPException(409, f"{item.name} is currently unavailable.")
        row = (
            db.query(CartItem).filter_by(user_id=user.id, food_id=item.food_id).first()
        )
        count = (row.quantity if row else 0) + item.quantity
        if count > 20:
            raise HTTPException(409, "Reorder would exceed the 20-per-dish limit.")
        if not row:
            row = CartItem(user_id=user.id, food_id=item.food_id)
        row.quantity = count
        db.add(row)
    db.commit()
    return cart("", user, db)
