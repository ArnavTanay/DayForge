import os
import uuid

import httpx
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import database  # noqa: F401  (loads .env)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")

if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
    raise ValueError("SUPABASE_URL or SUPABASE_PUBLISHABLE_KEY is missing")

ISSUER = f"{SUPABASE_URL}/auth/v1"
jwks_client = jwt.PyJWKClient(f"{ISSUER}/.well-known/jwks.json", cache_keys=True)
bearer = HTTPBearer(auto_error=False)


def unauthorized():
    return HTTPException(
        status_code=401,
        detail="Please log in again",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> uuid.UUID:
    if creds is None:
        raise unauthorized()

    token = creds.credentials

    try:
        alg = jwt.get_unverified_header(token).get("alg")

        if alg in ("ES256", "RS256"):
            # New signing keys: verify locally with the public key
            key = jwks_client.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                key,
                algorithms=[alg],
                audience="authenticated",
                issuer=ISSUER,
                options={"require": ["exp", "sub"]},
            )
            return uuid.UUID(claims["sub"])

        if alg == "HS256":
            # Legacy shared secret: ask Supabase if the token is valid
            res = httpx.get(
                f"{ISSUER}/user",
                headers={
                    "apikey": SUPABASE_PUBLISHABLE_KEY,
                    "Authorization": f"Bearer {token}",
                },
                timeout=10,
            )
            if res.status_code == 200:
                return uuid.UUID(res.json()["id"])
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(status_code=503, detail="Login service unreachable")
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Login service unreachable")
    except (jwt.PyJWTError, ValueError, KeyError):
        raise unauthorized()

    raise unauthorized()
