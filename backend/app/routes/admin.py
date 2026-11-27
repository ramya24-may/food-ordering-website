from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
import os
from uuid import uuid4
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import func
from .. import schemas as s
from ..auth import admin, profile
from ..db import database
from ..models import User, Food, Category, Order, Payment, Coupon
from ..services.catalog import present, selection
from ..services.orders import owned, transition, view

router = APIRouter(
    prefix="/admin", tags=["Restaurant operations"], dependencies=[Depends(admin)]
)
uploads = Path(os.getenv("UPLOAD_DIR", "uploads")).resolve()
uploads.mkdir(parents=True, exist_ok=True)


def require(db, model, key):
    row = db.get(model, key)
    if not row:
        raise HTTPException(404, "Record not found.")
    return row


@router.get("/overview")
def overview(db=Depends(database)):
    today = date.today()
    days = [today - timedelta(days=i) for i in reversed(range(7))]
    revenue = (
        db.query(Order)
        .join(Payment)
        .filter(Order.status == "Delivered", Payment.status == "Paid")
    )
    day = func.date(Order.created)
    sums = {
        str(d): int(value)
        for d, value in revenue.with_entities(day, func.sum(Order.total))
        .filter(day >= days[0])
        .group_by(day)
    }
    foods, sold = selection(db)
    return {
        "orders": db.query(Order).count(),
        "customers": db.query(User).filter_by(role="customer").count(),
        "foods": foods.count(),
        "revenue": int(revenue.with_entities(func.sum(Order.total)).scalar() or 0),
        "days": [{"date": str(d), "revenue": sums.get(str(d), 0)} for d in days],
        "best": [present(row) for row in foods.order_by(sold.desc(), Food.id).limit(5)],
        "recent": [view(o) for o in db.query(Order).order_by(Order.id.desc()).limit(5)],
    }


@router.post("/foods", status_code=201)
def add_food(data: s.FoodIn, db=Depends(database)):
    require(db, Category, data.category_id)
    food = Food(**data.model_dump())
    db.add(food)
    db.commit()
    return {"id": food.id}


@router.put("/foods/{key}")
def edit_food(key: int, data: s.FoodIn, db=Depends(database)):
    food = require(db, Food, key)
    require(db, Category, data.category_id)
    for field, value in data.model_dump().items():
        setattr(food, field, value)
    db.commit()
    return {"id": food.id}


@router.delete("/foods/{key}", status_code=204)
def archive(key: int, db=Depends(database)):
    food = require(db, Food, key)
    food.archived = True
    food.available = False
    db.commit()


@router.post("/images", status_code=201)
def upload(file: UploadFile = File(...)):
    content = file.file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(413, "Maximum image size is 5 MB.")
    try:
        with Image.open(BytesIO(content)) as source:
            if (
                source.format not in ("JPEG", "PNG", "WEBP")
                or source.width * source.height > 16000000
            ):
                raise HTTPException(
                    422, "Choose a JPEG, PNG or WebP under 16 megapixels."
                )
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((1400, 1400))
            name = uuid4().hex + ".webp"
            image.save(uploads / name, "WEBP", quality=85)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "Invalid image.") from exc
    return {"image": "/uploads/" + name}


@router.post("/categories", status_code=201)
def add_category(data: s.CategoryIn, db=Depends(database)):
    category = Category(name=data.name)
    db.add(category)
    db.commit()
    return category


@router.put("/categories/{key}")
def rename(key: int, data: s.CategoryIn, db=Depends(database)):
    category = require(db, Category, key)
    category.name = data.name
    db.commit()
    return category


@router.delete("/categories/{key}", status_code=204)
def delete_category(key: int, db=Depends(database)):
    if db.query(Food).filter_by(category_id=key).count():
        raise HTTPException(409, "Move dishes to another category first.")
    db.delete(require(db, Category, key))
    db.commit()


@router.get("/orders")
def orders(
    customer: int | None = None, page: int = Query(1, ge=1), db=Depends(database)
):
    q = db.query(Order)
    if customer is not None:
        q = q.filter_by(user_id=customer)
    return {
        "total": q.count(),
        "items": [
            {**view(o), "customer": profile(o.user)}
            for o in q.order_by(Order.id.desc()).offset((page - 1) * 15).limit(15)
        ],
    }


@router.patch("/orders/{key}")
def status(key: int, data: s.StatusIn, db=Depends(database)):
    order = owned(db, key)
    transition(order, data.status)
    db.commit()
    return view(order)


@router.get("/customers")
def customers(page: int = Query(1, ge=1), db=Depends(database)):
    q = db.query(User).filter_by(role="customer")
    return {
        "total": q.count(),
        "items": [
            profile(u) for u in q.order_by(User.id).offset((page - 1) * 20).limit(20)
        ],
    }


@router.patch("/customers/{key}")
def account(key: int, data: s.ActiveIn, db=Depends(database)):
    user = require(db, User, key)
    if user.role != "customer":
        raise HTTPException(403, "Only customer accounts can be managed.")
    user.active = data.active
    user.session_version += 1
    db.commit()
    return profile(user)


@router.get("/coupons")
def coupons(db=Depends(database)):
    return db.query(Coupon).order_by(Coupon.id.desc()).all()


@router.post("/coupons", status_code=201)
def create_coupon(data: s.CouponIn, db=Depends(database)):
    coupon = Coupon(**data.model_dump())
    db.add(coupon)
    db.commit()
    return coupon


@router.put("/coupons/{key}")
def edit_coupon(key: int, data: s.CouponIn, db=Depends(database)):
    coupon = require(db, Coupon, key)
    for field, value in data.model_dump().items():
        setattr(coupon, field, value)
    db.commit()
    return coupon
