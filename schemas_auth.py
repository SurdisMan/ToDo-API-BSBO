from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints

from models import UserRole

Password = Annotated[SecretStr, Field(min_length=8, max_length=128)]


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nickname: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50)]
    email: EmailStr = Field(max_length=100)
    password: Password


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str
    email: EmailStr
    role: UserRole


class UserWithTaskCount(UserResponse):
    task_count: int


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    old_password: Annotated[SecretStr, Field(min_length=1, max_length=128)]
    new_password: Password
