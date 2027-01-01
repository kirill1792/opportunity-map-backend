"""Локальное управление правами и перенос профилей из версии с входом по ID."""
import argparse
from getpass import getpass

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import passwords
from app.db.database import SessionLocal
from app.models.student_profile import StudentProfile  # noqa: F401
from app.models.user import User
from app.schemas.auth import Credentials, Username


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["activate", "promote", "demote"])
    parser.add_argument("username")
    parser.add_argument("--id", type=int, help="ID старой учётной записи")
    args = parser.parse_args()
    try:
        username = TypeAdapter(Username).validate_python(args.username)
    except ValidationError:
        parser.error("Логин должен содержать 3–32 символа A-Z, a-z, 0-9, _, . или -")
    with SessionLocal() as db:
        if args.action == "activate":
            if not args.id:
                parser.error("Укажите --id для переноса старой записи")
            user = db.get(User, args.id, with_for_update=True)
            if not user or user.password_hash or user.username or user.auth_provider != "dev_id":
                parser.error("Старая запись не найдена или уже активирована")
            password = getpass("Новый пароль: ")
            if password != getpass("Повторите пароль: "):
                parser.error("Пароли не совпадают")
            try:
                Credentials(username=username, password=password)
            except ValidationError:
                parser.error("Пароль должен содержать 8–128 символов")
            user.username = username
            user.password_hash = passwords.hash(password)
            user.auth_provider = "local"
        else:
            if args.id is not None:
                parser.error("--id используется только с activate")
            user = db.scalar(select(User).where(User.username == username).with_for_update())
            if not user:
                parser.error("Пользователь не найден")
            user.role = "admin" if args.action == "promote" else "student"
        user.token_version += 1
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            parser.error("Не удалось сохранить запись. Проверьте уникальность логина.")
        print(f"{user.username} — {user.role}")


if __name__ == "__main__":
    main()
