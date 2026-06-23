from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from shared_auth.supabase import (
    AuthenticatedUser,
    build_authenticated_user,
    get_auth_mode,
    verify_supabase_jwt,
)


_bearer = HTTPBearer(auto_error=False)


def get_composer_auth_mode() -> str:
    # off: no auth required (legacy/dev)
    # supabase: require and verify Supabase JWT
    return get_auth_mode("COMPOSER_AUTH_MODE")


def get_optional_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> Optional[AuthenticatedUser]:
    mode = get_composer_auth_mode()
    if mode == "off":
        return None

    if not creds or not creds.credentials:
        raise HTTPException(status_code=401, detail="Authentication required")

    token = creds.credentials
    claims = verify_supabase_jwt(token)
    return build_authenticated_user(claims)


def require_current_user(user: Optional[AuthenticatedUser] = Depends(get_optional_current_user)) -> AuthenticatedUser:
    if not user:
        raise HTTPException(status_code=401, detail='Authentication required')
    return user
