from sqlalchemy import func
from ..models import Food, Category, Review, Order, OrderItem


def selection(db):
    ratings = (
        db.query(
            Review.food_id,
            func.avg(Review.stars).label("rating"),
            func.count(Review.id).label("reviews"),
        )
        .group_by(Review.food_id)
        .subquery()
    )
    sales = (
        db.query(OrderItem.food_id, func.sum(OrderItem.quantity).label("sold"))
        .join(Order)
        .filter(Order.status == "Delivered")
        .group_by(OrderItem.food_id)
        .subquery()
    )
    sold = func.coalesce(sales.c.sold, 0)
    query = (
        db.query(Food, Category.name, ratings.c.rating, ratings.c.reviews, sold)
        .join(Category)
        .outerjoin(ratings, ratings.c.food_id == Food.id)
        .outerjoin(sales, sales.c.food_id == Food.id)
        .filter(Food.archived.is_(False))
    )
    return query, sold


def present(row):
    food, category, rating, reviews, sold = row
    return {
        **{
            k: getattr(food, k)
            for k in (
                "id",
                "category_id",
                "name",
                "description",
                "price",
                "veg",
                "available",
                "image",
            )
        },
        "category": category,
        "rating": round(float(rating), 1) if rating else None,
        "reviews": reviews or 0,
        "sold": sold,
    }


def review_view(row):
    return {
        "id": row.id,
        "food_id": row.food_id,
        "dish": row.food.name,
        "author": row.user.name,
        "stars": row.stars,
        "comment": row.comment,
        "created": row.created,
    }
