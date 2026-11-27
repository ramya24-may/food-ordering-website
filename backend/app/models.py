from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from .db import Base


def now():
    return datetime.now(timezone.utc)


def pk():
    return Column(Integer, primary_key=True)


def ref(table):
    return Column(Integer, ForeignKey(f"{table}.id"), nullable=False, index=True)


def string(size):
    return Column(String(size), nullable=False)


class User(Base):
    __tablename__ = "users"
    id = pk()
    name = string(80)
    email = Column(String(254), unique=True, nullable=False)
    password_hash = string(255)
    role = Column(String(12), nullable=False, default="customer")
    active = Column(Boolean, default=True, nullable=False)
    session_version = Column(Integer, default=0, nullable=False)


class Address(Base):
    __tablename__ = "addresses"
    id = pk()
    user_id = ref("users")
    label = string(40)
    address = string(400)
    phone = string(18)


class Category(Base):
    __tablename__ = "categories"
    id = pk()
    name = Column(String(70), unique=True, nullable=False)


class Food(Base):
    __tablename__ = "food_items"
    __table_args__ = (CheckConstraint("price > 0"),)
    id = pk()
    category_id = ref("categories")
    category = relationship(Category)
    name = string(100)
    description = string(600)
    price = Column(Integer, nullable=False)  # INR paise
    image = string(300)
    veg = Column(Boolean, nullable=False)
    available = Column(Boolean, default=True, nullable=False)
    archived = Column(Boolean, default=False, nullable=False)


class Favourite(Base):
    __tablename__ = "favourites"
    id = pk()
    user_id = ref("users")
    food_id = ref("food_items")
    __table_args__ = (UniqueConstraint("user_id", "food_id"),)


class CartItem(Base):
    __tablename__ = "cart_items"
    id = pk()
    user_id = ref("users")
    food_id = ref("food_items")
    food = relationship(Food)
    quantity = Column(Integer, nullable=False)
    __table_args__ = (
        UniqueConstraint("user_id", "food_id"),
        CheckConstraint("quantity BETWEEN 1 AND 20"),
    )


class Coupon(Base):
    __tablename__ = "coupons"
    id = pk()
    code = Column(String(32), unique=True, nullable=False)
    percent = Column(Integer, nullable=False)
    minimum = Column(Integer, nullable=False)
    expires = Column(Date, nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    __table_args__ = (
        CheckConstraint("percent BETWEEN 1 AND 100"),
        CheckConstraint("minimum >= 0"),
    )


class Order(Base):
    __tablename__ = "orders"
    id = pk()
    user_id = ref("users")
    user = relationship(User)
    request_key = string(64)
    created = Column(DateTime(timezone=True), default=now, nullable=False, index=True)
    status = string(24)
    recipient = string(80)
    address = string(400)
    phone = string(18)
    subtotal = Column(Integer, nullable=False)
    delivery = Column(Integer, nullable=False)
    discount = Column(Integer, nullable=False)
    total = Column(Integer, nullable=False)
    items = relationship(
        "OrderItem", order_by="OrderItem.id", cascade="all, delete-orphan"
    )
    payment = relationship("Payment", uselist=False, cascade="all, delete-orphan")
    usage = relationship("CouponUsage", uselist=False)
    __table_args__ = (UniqueConstraint("user_id", "request_key"),)


class OrderItem(Base):
    __tablename__ = "order_items"
    id = pk()
    order_id = ref("orders")
    food_id = ref("food_items")
    name = string(100)
    unit_price = Column(Integer, nullable=False)
    quantity = Column(Integer, nullable=False)
    __table_args__ = (CheckConstraint("quantity > 0 AND unit_price > 0"),)


class Payment(Base):
    __tablename__ = "payments"
    id = pk()
    order_id = Column(Integer, ForeignKey("orders.id"), unique=True, nullable=False)
    method = string(16)
    status = string(20)
    gateway_order = Column(String(100), unique=True)
    gateway_payment = Column(String(100), unique=True)


class CouponUsage(Base):
    __tablename__ = "coupon_usage"
    id = pk()
    order_id = Column(Integer, ForeignKey("orders.id"), unique=True, nullable=False)
    coupon_id = ref("coupons")
    code = string(32)


class Review(Base):
    __tablename__ = "reviews"
    id = pk()
    user_id = ref("users")
    user = relationship(User)
    food_id = ref("food_items")
    food = relationship(Food)
    stars = Column(Integer, nullable=False)
    comment = Column(Text, nullable=False)
    created = Column(DateTime(timezone=True), default=now, nullable=False)
    __table_args__ = (
        UniqueConstraint("user_id", "food_id"),
        CheckConstraint("stars BETWEEN 1 AND 5"),
    )
