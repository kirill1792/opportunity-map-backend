from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.security import dummy_hash, issue_token, passwords
from app.db.database import get_db
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.auth import Account, Credentials, Registration, SessionRead

router = APIRouter(prefix="/auth", tags=["auth"])


def session_for(user: User) -> SessionRead:
    return SessionRead(access_token=issue_token(user), user=Account.model_validate(user))


@router.post("/register", status_code=201)
def register(data: Registration, db: Session = Depends(get_db)) -> SessionRead:
    user = User(
        username=data.username,
        password_hash=passwords.hash(data.password.get_secret_value()),
        student_profile=StudentProfile(**data.profile.model_dump()),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if db.scalar(select(User.id).where(User.username == data.username)) is not None:
            raise HTTPException(409, "Username already taken") from exc
        raise
    return session_for(user)


@router.post("/login")
def login(data: Credentials, db: Session = Depends(get_db)) -> SessionRead:
    user = db.scalar(select(User).where(User.username == data.username))
    digest = user.password_hash if user and user.password_hash else dummy_hash
    valid = passwords.verify(data.password.get_secret_value(), digest)
    if not user or not user.password_hash or not valid:
        raise HTTPException(401, "Incorrect username or password")
    return session_for(user)


@router.get("/me", response_model=Account)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout", status_code=204)
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    # Все ранее выданные токены пользователя становятся недействительными.
    db.execute(update(User).where(User.id == user.id).values(token_version=User.token_version + 1))
    db.commit()
