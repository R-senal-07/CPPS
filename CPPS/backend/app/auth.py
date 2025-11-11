import os
from fastapi import Depends, HTTPException, Header
from typing import Optional, Tuple
import firebase_admin
from firebase_admin import credentials, auth as fb_auth

_initialized = False

def _init_firebase():
    global _initialized
    if _initialized:
        return
    cred_path = os.getenv("FIREBASE_CREDENTIALS_JSON")
    if cred_path and not firebase_admin._apps:
        try:
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
        except Exception:
            # allow running without admin SDK configured (will reject verification)
            pass
    _initialized = True


def verify_token_and_email(authorization: Optional[str]) -> Tuple[str, dict]:
    _init_firebase()
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        decoded = fb_auth.verify_id_token(token)
        email = decoded.get("email")
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token (no email)")
        return email, decoded
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid ID token")


def require_user(authorization: Optional[str] = Header(None)):
    email, claims = verify_token_and_email(authorization)
    return {"email": email, "claims": claims}


def require_admin(authorization: Optional[str] = Header(None)):
    info = require_user(authorization)
    admin_emails = [e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()]
    if info["email"].lower() not in admin_emails:
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return info


