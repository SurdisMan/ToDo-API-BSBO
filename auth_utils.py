import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=24)
password_hasher = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hasher.hash("dummy-password-for-unknown-accounts")


def get_secret_key() -> str:
    secret = os.environ.get("SECRET_KEY", "")
    if len(secret.encode()) < 32:
        raise RuntimeError("Укажите в .env SECRET_KEY длиной не менее 32 байт.")
    return secret


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + TOKEN_LIFETIME},
        get_secret_key(),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    payload = jwt.decode(
        token, get_secret_key(), algorithms=[ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )
    user_id = int(payload["sub"])
    if not 0 < user_id <= 2_147_483_647:
        raise ValueError("ID пользователя вне поддерживаемого диапазона")
    return user_id
