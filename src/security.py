import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash
from jwt.exceptions import InvalidTokenError


# Ortam degiskenlerini yukle
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# JWT ayarlari
SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = os.environ["JWT_ALGORITHM"]
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.environ["JWT_ACCESS_TOKEN_EXPIRE_MINUTES"]
)

if len(SECRET_KEY) < 32 or SECRET_KEY == "BURAYA_GUVENLI_ANAHTAR_OLUSTURUN":
    raise RuntimeError("JWT gizli anahtari guvenli degil.")

if ALGORITHM != "HS256":
    raise RuntimeError("Desteklenmeyen JWT algoritmasi.")

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError("Token suresi gecersiz.")


# Argon2 parola hash mekanizmasi
password_hash = PasswordHash.recommended()


def sifre_hashle(sifre: str) -> str:
    return password_hash.hash(sifre)


def sifre_dogrula(
    sifre: str,
    kayitli_hash: str
) -> bool:
    return password_hash.verify(sifre, kayitli_hash)


def token_olustur(kullanici_id: int) -> str:
    simdi = datetime.now(timezone.utc)

    payload = {
        "sub": str(kullanici_id),
        "iat": simdi,
        "exp": simdi + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "type": "access"
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def token_dogrula(token: str) -> int | None:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": ["sub", "iat", "exp", "type"]
            }
        )

        if payload.get("type") != "access":
            return None

        kullanici_id = int(payload["sub"])

        if kullanici_id <= 0:
            return None

        return kullanici_id

    except (InvalidTokenError, ValueError, TypeError):
        return None
