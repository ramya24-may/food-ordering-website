from datetime import date
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)
]
Phone = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9][0-9 ()-]{7,16}$")
]
Street = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=8, max_length=400)
]
Password = Annotated[str, Field(min_length=10, max_length=128)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=128)]


class Register(Login):
    name: Name
    password: Password


class Profile(Input):
    name: Name
    email: EmailStr


class PasswordChange(Input):
    current: str = Field(max_length=128)
    new: Password


class AddressIn(Input):
    label: Name
    address: Street
    phone: Phone


class Quantity(Input):
    quantity: int = Field(ge=0, le=20)


class Checkout(Input):
    recipient: Name
    address: Street
    phone: Phone
    method: Literal["cod", "razorpay"]
    coupon: str = Field(default="", max_length=32)
    request_key: str = Field(min_length=8, max_length=64)


class Proof(Input):
    payment_id: str = Field(pattern=r"^pay_[A-Za-z0-9]+$", max_length=100)
    signature: str = Field(pattern=r"^[0-9a-f]{64}$")


class ReviewIn(Input):
    stars: int = Field(ge=1, le=5)
    comment: str = Field(min_length=4, max_length=800)


class CategoryIn(Input):
    name: Name


class FoodIn(Input):
    name: Name
    category_id: int = Field(gt=0)
    description: str = Field(min_length=8, max_length=600)
    price: int = Field(gt=0, le=10000000)
    image: str = Field(
        pattern=r"^/(images|uploads)/[a-zA-Z0-9_-]+\.(webp|jpg|png)$", max_length=300
    )
    veg: bool
    available: bool


class CouponIn(Input):
    code: str = Field(pattern=r"^[A-Z0-9_-]{3,32}$")
    percent: int = Field(ge=1, le=100)
    minimum: int = Field(ge=0, le=10000000)
    expires: date
    active: bool


class StatusIn(Input):
    status: Literal[
        "Confirmed", "Preparing", "Out for Delivery", "Delivered", "Cancelled"
    ]


class ActiveIn(Input):
    active: bool
