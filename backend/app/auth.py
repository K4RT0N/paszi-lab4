import os
from typing import Annotated

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import User, get_db

router = APIRouter(prefix="/api")
Database = Annotated[Session, Depends(get_db)]

if os.getenv("HASH_SCHEME", "argon2id") != "argon2id":
    raise ValueError("Поддерживается HASH_SCHEME=argon2id")

hasher = PasswordHasher(
    time_cost=int(os.getenv("ARGON2_TIME_COST", "3")),
    memory_cost=int(os.getenv("ARGON2_MEMORY_COST", "65536")),
    parallelism=int(os.getenv("ARGON2_PARALLELISM", "4")),
    type=Type.ID,
)


class Credentials(BaseModel):
    login: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=1, max_length=256)


def current_user(request: Request, db: Database) -> User:
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(401, "Сначала войдите")
    return user


@router.post("/login")
def login(data: Credentials, request: Request, db: Database) -> dict[str, str]:
    user = db.scalar(select(User).where(User.login == data.login))
    if user is None:
        raise HTTPException(401, "Неверный логин или пароль")
    try:
        hasher.verify(user.password_hash, data.password)
    except VerificationError:
        raise HTTPException(401, "Неверный логин или пароль") from None

    request.session.clear()
    request.session["user_id"] = user.id
    return {"login": user.login}


@router.get("/session")
def session(user: Annotated[User, Depends(current_user)]) -> dict[str, str]:
    return {"login": user.login}


@router.post("/logout")
def logout(request: Request) -> dict[str, str]:
    request.session.clear()
    return {"message": "Вы вышли"}
