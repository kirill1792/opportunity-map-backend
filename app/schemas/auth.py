from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from app.schemas.student_profile import StudentProfileCreate

Username = Annotated[str, StringConstraints(
    strip_whitespace=True, to_lower=True, pattern=r"^[a-zA-Z0-9_.-]{3,32}$"
)]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Username
    password: SecretStr = Field(min_length=8, max_length=128)


class Registration(Credentials):
    profile: StudentProfileCreate


class Account(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: Literal["student", "admin"]


class SessionRead(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Account
