from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from ..auth import authenticated, lock_user
from ..db import database
from ..models import Category, Food, Order, OrderItem, Review, Favourite, Coupon
from ..schemas import ReviewIn
from ..services.catalog import selection, present, review_view

router = APIRouter(tags=["Menu"])


@router.get("/categories")
def categories(db=Depends(database)):
    return db.query(Category).order_by(Category.id).all()


@router.get("/foods")
def foods(
    q: str = Query("", max_length=100),
    category: int | None = None,
    veg: bool | None = None,
    sort: Literal["popular", "low", "high", "recommended"] = "popular",
    page: int = Query(1, ge=1),
    size: int = Query(12, ge=1, le=100),
    db=Depends(database),
):
    query, sold = selection(db)
    if q.strip():
        query = query.filter(Food.name.icontains(q.strip(), autoescape=True))
    if category is not None:
        query = query.filter(Food.category_id == category)
    if veg is not None:
        query = query.filter(Food.veg == veg)
    ordering = {
        "popular": sold.desc(),
        "low": Food.price.asc(),
        "high": Food.price.desc(),
        "recommended": Food.id.asc(),
    }
    total = query.count()
    rows = (
        query.order_by(ordering[sort], Food.id)
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return {"items": [present(row) for row in rows], "total": total, "page": page}


@router.get("/foods/{key}")
def detail(key: int, db=Depends(database)):
    row = selection(db)[0].filter(Food.id == key).first()
    if not row:
        raise HTTPException(404, "Dish not found.")
    return present(row)


@router.get("/reviews")
def reviews(
    food_id: int | None = None, page: int = Query(1, ge=1), db=Depends(database)
):
    query = db.query(Review).join(Food).filter(Food.archived.is_(False))
    if food_id is not None:
        query = query.filter(Review.food_id == food_id)
    return {
        "total": query.count(),
        "items": [
            review_view(r)
            for r in query.order_by(Review.created.desc(), Review.id.desc())
            .offset((page - 1) * 6)
            .limit(6)
        ],
    }


@router.put("/foods/{key}/review")
def review(key: int, data: ReviewIn, user=Depends(authenticated), db=Depends(database)):
    lock_user(db, user)
    bought = (
        db.query(OrderItem)
        .join(Order)
        .filter(
            Order.user_id == user.id,
            Order.status == "Delivered",
            OrderItem.food_id == key,
        )
        .first()
    )
    if not bought:
        raise HTTPException(403, "Reviews open after your order is delivered.")
    row = db.query(Review).filter_by(user_id=user.id, food_id=key).first() or Review(
        user_id=user.id, food_id=key
    )
    row.stars, row.comment = data.stars, data.comment
    db.add(row)
    db.commit()
    return review_view(row)


@router.get("/me/favourites")
def favourites(user=Depends(authenticated), db=Depends(database)):
    query, _ = selection(db)
    return [
        present(row)
        for row in query.join(Favourite, Favourite.food_id == Food.id)
        .filter(Favourite.user_id == user.id)
        .order_by(Favourite.id)
        .all()
    ]


@router.put("/me/favourites/{key}", status_code=204)
def save(key: int, user=Depends(authenticated), db=Depends(database)):
    lock_user(db, user)
    detail(key, db)
    if not db.query(Favourite).filter_by(food_id=key, user_id=user.id).first():
        db.add(Favourite(food_id=key, user_id=user.id))
    db.commit()


@router.delete("/me/favourites/{key}", status_code=204)
def unsave(key: int, user=Depends(authenticated), db=Depends(database)):
    db.query(Favourite).filter_by(food_id=key, user_id=user.id).delete()
    db.commit()


@router.get("/offers")
def offers(db=Depends(database)):
    return (
        db.query(Coupon)
        .filter(Coupon.active.is_(True), Coupon.expires >= date.today())
        .order_by(Coupon.id)
        .all()
    )
