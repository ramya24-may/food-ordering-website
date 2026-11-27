from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import schemas as s
from ..auth import authenticated, hasher, matches, profile, token
from ..db import database
from ..models import Address, User

router = APIRouter(tags=["Accounts"])
dummy_hash = hasher.hash("invalid-account-timing-equalizer")


@router.post("/auth/register", status_code=201)
def register(data: s.Register, db: Session = Depends(database)):
    user = User(
        email=data.email.lower(),
        name=data.name,
        password_hash=hasher.hash(data.password),
    )
    db.add(user)
    db.commit()
    return {"token": token(user), "user": profile(user)}


@router.post("/auth/login")
def login(data: s.Login, db: Session = Depends(database)):
    user = db.query(User).filter_by(email=data.email.lower()).first()
    valid = matches(user.password_hash if user else dummy_hash, data.password)
    if not user or not valid or not user.active:
        raise HTTPException(401, "Invalid email or password.")
    return {"token": token(user), "user": profile(user)}


@router.get("/me")
def me(user=Depends(authenticated)):
    return profile(user)


@router.patch("/me")
def edit(data: s.Profile, user=Depends(authenticated), db=Depends(database)):
    user.name, user.email = data.name, data.email.lower()
    db.commit()
    return profile(user)


@router.post("/auth/logout", status_code=204)
def logout(user=Depends(authenticated), db=Depends(database)):
    user.session_version += 1
    db.commit()


@router.put("/me/password", status_code=204)
def password(data: s.PasswordChange, user=Depends(authenticated), db=Depends(database)):
    if not matches(user.password_hash, data.current):
        raise HTTPException(400, "Current password is incorrect.")
    user.password_hash = hasher.hash(data.new)
    user.session_version += 1
    db.commit()


@router.get("/me/addresses")
def addresses(user=Depends(authenticated), db=Depends(database)):
    return db.query(Address).filter_by(user_id=user.id).order_by(Address.id).all()


@router.post("/me/addresses", status_code=201)
def add_address(data: s.AddressIn, user=Depends(authenticated), db=Depends(database)):
    row = Address(user_id=user.id, **data.model_dump())
    db.add(row)
    db.commit()
    return row


@router.delete("/me/addresses/{key}", status_code=204)
def remove_address(key: int, user=Depends(authenticated), db=Depends(database)):
    if not db.query(Address).filter_by(user_id=user.id, id=key).delete():
        raise HTTPException(404, "Address not found.")
    db.commit()
