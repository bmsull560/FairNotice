"""User accounts, authentication, receipt association, and sharing for FairNotice."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import bcrypt
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from .auth import require_api_key
from .rate_limit import check_rate_limit
from .security import get_abuse_monitor
from .store import add_share_token, assign_owner, get_receipt, list_receipts

router = APIRouter(prefix="/auth", tags=["accounts"])
receipts_router = APIRouter(prefix="/receipts", tags=["receipts"])
sharing_router = APIRouter(prefix="/shared", tags=["sharing"])


def record_analytics_event(event_type: str) -> None:
    """Record an analytics event if analytics module is available."""
    try:
        from .analytics import record_event, EventType

        record_event(EventType(event_type))
    except Exception:
        pass

_users: dict[str, "User"] = {}
_sessions: dict[str, "UserSession"] = {}
_share_links: dict[str, "ShareLink"] = {}
_login_gov_states: set[str] = set()


class PrivacySettings(BaseModel):
    """User privacy preferences."""

    language_preference: str = "en"
    email_notifications: bool = True
    sms_notifications: bool = False
    share_expiry_days: int = 30


class User(BaseModel):
    """A FairNotice citizen account."""

    user_id: str
    email: str
    hashed_password: str
    state_id_verified: bool = False
    created_at: datetime
    privacy_settings: PrivacySettings = Field(default_factory=PrivacySettings)

    def model_dump(self, **kwargs: Any) -> dict[str, Any]:
        data = super().model_dump(**kwargs)
        data.pop("hashed_password", None)
        return data


class UserSession(BaseModel):
    """An authenticated session token."""

    session_token: str
    user_id: str
    created_at: datetime
    expires_at: datetime


class ShareLink(BaseModel):
    """A time-limited, revocable link to share a receipt."""

    share_token: str
    receipt_id: str
    created_by: str
    created_at: datetime
    expires_at: datetime
    access_count: int = 0


class RegisterRequest(BaseModel):
    email: str
    password: str
    state_id: str | None = None


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginGovCallback(BaseModel):
    """A simulated Login.gov identity assertion for the stub endpoint."""

    email: str
    state: str
    state_id_verified: bool = True


class LoginGovInitiateResponse(BaseModel):
    """Response from initiating a Login.gov-style authentication."""

    authorization_url: str
    state: str
    identity_provider: str = "login.gov-stub"


class PrivacyUpdateRequest(BaseModel):
    privacy_settings: PrivacySettings


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def _generate_id() -> str:
    return uuid4().hex[:16]


def _generate_token() -> str:
    return uuid4().hex


def _rate_limited(api_key: str = Depends(require_api_key)) -> str:
    check_rate_limit(api_key)
    return api_key


def _get_current_user(
    session_token: str | None = Header(None, alias="X-Session-Token"),
) -> User | None:
    """Resolve a session token to a user, if valid."""
    if session_token is None:
        return None
    session = _sessions.get(session_token)
    if session is None or session.expires_at < datetime.now(timezone.utc):
        return None
    return _users.get(session.user_id)


def _require_user(user: User | None = Depends(_get_current_user)) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid session token required",
        )
    return user


@router.post("/register", response_model=dict[str, Any])
def register(request: RegisterRequest, _api_key: str = Depends(_rate_limited)):
    """Create a new FairNotice account."""
    email = request.email.lower().strip()
    if email in {u.email for u in _users.values()}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        user_id=_generate_id(),
        email=email,
        hashed_password=_hash_password(request.password),
        state_id_verified=bool(request.state_id),
        created_at=datetime.now(timezone.utc),
    )
    _users[user.user_id] = user
    return {"user": user.model_dump(), "message": "Account created"}


@router.post("/login", response_model=dict[str, Any])
def login(request: LoginRequest, _api_key: str = Depends(_rate_limited)):
    """Authenticate and return a session token."""
    email = request.email.lower().strip()
    user = next((u for u in _users.values() if u.email == email), None)
    if user is None or not _verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    now = datetime.now(timezone.utc)
    session = UserSession(
        session_token=_generate_token(),
        user_id=user.user_id,
        created_at=now,
        expires_at=now + timedelta(days=7),
    )
    _sessions[session.session_token] = session
    return {"session_token": session.session_token, "user": user.model_dump()}


@router.get("/login-gov", response_model=LoginGovInitiateResponse)
def login_gov_initiate(_api_key: str = Depends(_rate_limited)):
    """Initiate a Login.gov-style federated identity authentication.

    This is a stub implementation that returns a placeholder authorization URL
    and a state nonce. In production this would redirect to Login.gov's
    `/openid_connect/authorize` endpoint.
    """
    state = _generate_token()
    _login_gov_states.add(state)
    return LoginGovInitiateResponse(
        authorization_url=f"https://idp.example.gov/openid_connect/authorize?state={state}",
        state=state,
    )


@router.post("/login-gov/callback", response_model=dict[str, Any])
def login_gov_callback(
    callback: LoginGovCallback,
    _api_key: str = Depends(_rate_limited),
):
    """Process a simulated Login.gov identity assertion.

    Validates the state nonce, creates an account if necessary, and marks the
    user as state-ID verified.
    """
    if callback.state not in _login_gov_states:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired Login.gov state",
        )
    _login_gov_states.discard(callback.state)

    email = callback.email.lower().strip()
    user = next((u for u in _users.values() if u.email == email), None)
    now = datetime.now(timezone.utc)
    if user is None:
        user = User(
            user_id=_generate_id(),
            email=email,
            hashed_password="",
            state_id_verified=True,
            created_at=now,
        )
        _users[user.user_id] = user
    user.state_id_verified = callback.state_id_verified

    session = UserSession(
        session_token=_generate_token(),
        user_id=user.user_id,
        created_at=now,
        expires_at=now + timedelta(days=7),
    )
    _sessions[session.session_token] = session
    record_analytics_event("login_gov_authenticated")
    return {
        "session_token": session.session_token,
        "user": user.model_dump(),
        "identity_provider": "login.gov-stub",
    }


@router.post("/logout", response_model=dict[str, str])
def logout(
    user: User = Depends(_require_user),
    session_token: str = Header(..., alias="X-Session-Token"),
    _api_key: str = Depends(_rate_limited),
):
    """Invalidate the current session."""
    _sessions.pop(session_token, None)
    return {"message": "Logged out"}


@router.get("/me", response_model=dict[str, Any])
def get_me(user: User = Depends(_require_user), _api_key: str = Depends(_rate_limited)):
    """Return the current user's profile."""
    return user.model_dump()


@receipts_router.post("/{receipt_id}/link", response_model=dict[str, Any])
def link_receipt_to_account(
    receipt_id: str,
    user: User = Depends(_require_user),
    _api_key: str = Depends(_rate_limited),
):
    """Associate an anonymous receipt with the logged-in user."""
    receipt = assign_owner(receipt_id, user.user_id)
    if receipt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found",
        )
    return receipt.model_dump()


@receipts_router.get("/mine", response_model=list[dict[str, Any]])
def list_my_receipts(
    user: User = Depends(_require_user),
    _api_key: str = Depends(_rate_limited),
):
    """Return all receipts owned by the current user."""
    return [receipt.model_dump() for receipt in list_receipts(owner_id=user.user_id)]


@receipts_router.post("/{receipt_id}/share", response_model=dict[str, Any])
def share_receipt(
    receipt_id: str,
    user: User = Depends(_require_user),
    _api_key: str = Depends(_rate_limited),
):
    """Create a shareable link for a receipt owned by the user."""
    receipt = get_receipt(receipt_id)
    if receipt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found",
        )
    if receipt.owner_id != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Receipt does not belong to this account",
        )

    now = datetime.now(timezone.utc)
    share = ShareLink(
        share_token=_generate_token(),
        receipt_id=receipt_id,
        created_by=user.user_id,
        created_at=now,
        expires_at=now + timedelta(days=user.privacy_settings.share_expiry_days),
    )
    _share_links[share.share_token] = share
    add_share_token(receipt_id, share.share_token)
    record_analytics_event("share_link_created")
    return {
        "share_token": share.share_token,
        "expires_at": share.expires_at.isoformat(),
        "share_url": f"/shared/{share.share_token}",
    }


@sharing_router.get("/{share_token}", response_model=dict[str, Any])
def view_shared_receipt(
    share_token: str,
    _api_key: str = Depends(_rate_limited),
):
    """Return a receipt summary via a share token."""
    share = _share_links.get(share_token)
    if share is None or share.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Share link not found or expired",
        )

    receipt = get_receipt(share.receipt_id)
    if receipt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found",
        )

    share.access_count += 1
    return {
        "receipt_id": receipt.receipt_id,
        "life_event": receipt.life_event,
        "jurisdiction": receipt.jurisdiction,
        "answer_summary": receipt.elements.answer[:500],
        "authority_status": receipt.elements.authority_status,
        "shared_at": share.created_at.isoformat(),
        "expires_at": share.expires_at.isoformat(),
    }


@router.get("/users/me/export", response_model=dict[str, Any])
def export_user_data(
    user: User = Depends(_require_user),
    _api_key: str = Depends(_rate_limited),
):
    """Return all data associated with the current user (GDPR-style export)."""
    from . import escalation_store, notification_store

    receipts = list_receipts(owner_id=user.user_id)
    return {
        "user": user.model_dump(),
        "receipts": [r.model_dump() for r in receipts],
        "notifications": [
            n.model_dump()
            for n in notification_store.list_notifications()
            if n.receipt_id in {r.receipt_id for r in receipts}
        ],
        "escalations": [
            case.model_dump()
            for case in escalation_store.list_all_cases()
            if case.receipt_id in {r.receipt_id for r in receipts}
        ],
    }


@router.patch("/users/me/privacy", response_model=dict[str, Any])
def update_privacy(
    request: PrivacyUpdateRequest,
    user: User = Depends(_require_user),
    _api_key: str = Depends(_rate_limited),
):
    """Update the current user's privacy settings."""
    user.privacy_settings = request.privacy_settings
    return user.model_dump()


def reset_user_data() -> None:
    """Clear all users, sessions, share links, and Login.gov states — intended for tests."""
    _users.clear()
    _sessions.clear()
    _share_links.clear()
    _login_gov_states.clear()
