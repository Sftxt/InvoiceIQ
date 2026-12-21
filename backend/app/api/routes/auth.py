from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import AuthResponse, AuthUserResponse, LoginRequest, RegisterRequest
from app.services.auth import AuthenticationError, create_access_token, decode_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)


def _user_response(user: User) -> AuthUserResponse:
    return AuthUserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    email = payload.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=422, detail="A valid email address is required")
    if db.query(User).filter(User.email == email).first() is not None:
        raise HTTPException(status_code=409, detail="Email address is already registered")

    user = User(email=email, password_hash=hash_password(payload.password), role="reviewer", is_active=True)
    db.add(user)
    db.commit()
    db.refresh(user)

    try:
        token = create_access_token(user.id, user.role)
    except AuthenticationError as exc:
        raise HTTPException(status_code=500, detail="Authentication service unavailable") from exc
    return AuthResponse(access_token=token, user=_user_response(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    try:
        token = create_access_token(user.id, user.role)
    except AuthenticationError as exc:
        raise HTTPException(status_code=500, detail="Authentication service unavailable") from exc
    return AuthResponse(access_token=token, user=_user_response(user))


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")

    try:
        payload = decode_access_token(credentials.credentials)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    user = db.get(User, payload["sub"])
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Authenticated user is inactive or unavailable")
    if payload.get("role") != user.role:
        raise HTTPException(status_code=401, detail="Access token role is invalid")
    return user


def require_role(*allowed_roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return dependency


@router.post("/logout")
def logout(user: User = Depends(get_current_user)) -> dict:
    return {"status": "logged_out", "message": "Discard the access token on the client"}


@router.get("/me", response_model=AuthUserResponse)
def me(user: User = Depends(get_current_user)) -> AuthUserResponse:
    return _user_response(user)


@router.get("/admin/users", response_model=list[AuthUserResponse])
def list_users(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))) -> list[AuthUserResponse]:
    del user
    return [_user_response(item) for item in db.query(User).order_by(User.created_at.asc()).all()]
