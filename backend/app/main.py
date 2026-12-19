import json
import logging
import os
import re
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from . import access, auth
from .auth import hasher
from .db import User, get_db

app = FastAPI(title="ПАСЗИ — лабораторная № 4")
logger = logging.getLogger("uvicorn.error")

secret_key = os.getenv("SECRET_KEY")
if not secret_key or secret_key == "replace-for-future-auth":
    secret_key = secrets.token_urlsafe(32)

app.add_middleware(SessionMiddleware, secret_key=secret_key, same_site="strict")
app.include_router(auth.router)
app.include_router(access.router)


class Registration(BaseModel):
    login: str
    password: str

    @field_validator("login")
    @classmethod
    def validate_login(cls, login: str) -> str:
        if not re.fullmatch(r"[a-zA-Z0-9._-]{3,32}", login):
            raise ValueError("Логин: 3–32 символа. Разрешены латинские буквы, цифры и . _ -")
        return login

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        if not 8 <= len(password) <= 256:
            raise ValueError("Пароль должен содержать от 8 до 256 символов")
        if not (
            any(char.isupper() for char in password)
            and any(char.islower() for char in password)
            and any(char.isdecimal() for char in password)
            and any(char.isprintable() and not char.isalnum() and not char.isspace() for char in password)
        ):
            raise ValueError("В пароле нужны заглавная и строчная буквы, цифра и спецсимвол")
        return password


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    messages = []
    for error in exc.errors():
        reason = error.get("ctx", {}).get("error")
        field = error["loc"][-1]
        if isinstance(reason, ValueError):
            messages.append(str(reason))
        elif field == "login":
            messages.append("Укажите логин строкой")
        elif field == "password":
            messages.append("Укажите пароль строкой")

    if request.url.path == "/api/register":
        logger.info(json.dumps({"event": "registration_validation_failed", "status": 422}))
    return JSONResponse(
        status_code=422,
        content={"detail": " ".join(messages) or "Проверьте поля и параметры запроса"},
    )


@app.post("/api/register", status_code=status.HTTP_201_CREATED)
def register(data: Registration, db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    user = User(login=data.login, password_hash=hasher.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        if isinstance(exc, IntegrityError) and getattr(
            getattr(exc.orig, "diag", None), "constraint_name", None
        ) == "ix_users_login":
            logger.info(json.dumps({"event": "registration_duplicate_login", "status": 409}))
            raise HTTPException(409, "Этот логин уже занят") from None
        logger.error(json.dumps({"event": "registration_database_error", "status": 500}))
        raise HTTPException(500, "Ошибка базы данных. Попробуйте позже") from None

    logger.info(json.dumps({"event": "registration_success", "status": 201}))
    return {"message": "Пользователь создан"}
