"""Insert restaurant data. Demo identities are opt-in and restricted to development."""

import argparse
import json
import os
from datetime import date, timedelta
from pathlib import Path
from .auth import hasher
from .db import Session
from .models import (
    Address,
    Category,
    Coupon,
    Food,
    Order,
    OrderItem,
    Payment,
    Review,
    User,
    now,
)


def seed(db, demo=False):
    if demo and os.getenv("APP_ENV") != "development":
        raise RuntimeError("Demo accounts require APP_ENV=development")
    if not db.query(Category).first():
        names = [
            "Biryani",
            "South Indian",
            "Pizza",
            "Burgers",
            "Chinese",
            "Desserts",
            "Beverages",
        ]
        categories = {n: Category(name=n) for n in names}
        db.add_all(categories.values())
        for row in json.loads(Path(__file__).with_name("menu.json").read_text()):
            category = categories[row.pop("category")]
            db.add(
                Food(**row, category=category, available=row["name"] != "Mysore pak")
            )
        db.add(
            Coupon(
                code="LEAF15",
                percent=15,
                minimum=29900,
                expires=date.today() + timedelta(days=180),
                active=True,
            )
        )
        db.flush()
    if demo and not db.query(User).filter_by(email="admin@curryleaf.example").first():
        from secrets import token_urlsafe

        manager = User(
            name="Kitchen Manager",
            email="admin@curryleaf.example",
            role="admin",
            password_hash=hasher.hash("KitchenDemo!24"),
        )
        db.add(manager)
        foods = db.query(Food).order_by(Food.id).all()
        notes = [
            "The fried onions and the spicing were spot on.",
            "Arrived warm, with plenty of chutney on the side.",
            "Good portion and a beautifully crisp base.",
            "Light, fragrant and just sweet enough.",
        ]
        for i, name in enumerate(
            ["Ananya Rao", "Kabir Shah", "Meera Iyer", "Arjun Das"]
        ):
            user = User(
                name=name,
                email=(
                    "customer@curryleaf.example"
                    if i == 0
                    else f"guest{i}@curryleaf.example"
                ),
                password_hash=hasher.hash(
                    "CustomerDemo!24" if i == 0 else token_urlsafe(32)
                ),
            )
            db.add(user)
            db.flush()
            db.add(
                Address(
                    user_id=user.id,
                    label="Home",
                    address="12 Sample Lane, Indiranagar, Bengaluru 560038",
                    phone="9000000000",
                )
            )
            for j in range(0, len(foods), 4):
                food = foods[(j + i) % len(foods)]
                qty = 1 + (j + i) % 3
                total = qty * food.price
                delivery = 3500 if total < 49900 else 0
                order = Order(
                    user_id=user.id,
                    request_key=f"sample-{i}-{j}",
                    created=now() - timedelta(days=(i + j // 4) % 7),
                    recipient=name,
                    address="12 Sample Lane, Indiranagar, Bengaluru",
                    phone="9000000000",
                    status="Delivered",
                    subtotal=total,
                    delivery=delivery,
                    discount=0,
                    total=total + delivery,
                )
                order.items = [
                    OrderItem(
                        food_id=food.id,
                        name=food.name,
                        unit_price=food.price,
                        quantity=qty,
                    )
                ]
                order.payment = Payment(method="cod", status="Paid")
                db.add(order)
                comment = (
                    notes[i]
                    if j == 0
                    else [
                        "A generous portion. Would order again.",
                        "The seasoning worked well for me.",
                        "A lovely addition to lunch.",
                        "Exactly what I wanted for dinner.",
                    ][i]
                )
                db.add(
                    Review(
                        user_id=user.id,
                        food_id=food.id,
                        stars=4 + (i + j // 4) % 2,
                        comment=comment,
                        created=now() - timedelta(days=j + 1, hours=i),
                    )
                )
    db.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    with Session() as db:
        seed(db, args.demo)
