"""Authentication use cases and token lifecycle."""

from jose import JWTError

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.models import User
from app.repositories.users import UserRepository
from app.schemas.auth import TokenPair, UserRegister, UserRole

INVALID_CREDENTIALS = "Incorrect email or password"


class AuthService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._users = UserRepository(session)

    def register(self, payload: UserRegister) -> User:
        email = str(payload.email)
        if self._users.get_by_email(email) is not None:
            raise ApiError(409, "email_in_use", "An account with this email already exists")
        try:
            user = self._users.create(email, payload.full_name, hash_password(payload.password))
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise ApiError(
                409, "email_in_use", "An account with this email already exists"
            ) from exc
        return user

    def authenticate(self, email: str, password: str) -> TokenPair:
        user = self._users.get_by_email(email.strip().casefold())
        if user is None or not user.is_active or not verify_password(password, user.password_hash):
            raise ApiError(401, "invalid_credentials", INVALID_CREDENTIALS)
        return self._issue_pair(user)

    def refresh(self, token: str) -> TokenPair:
        try:
            claims = decode_token(token, "refresh")
            user_id = int(claims["sub"])
        except (JWTError, KeyError, TypeError, ValueError) as exc:
            raise ApiError(
                401, "invalid_refresh_token", "Refresh token is invalid or expired"
            ) from exc
        user = self._users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise ApiError(401, "invalid_refresh_token", "Refresh token is invalid or expired")
        return self._issue_pair(user)

    @staticmethod
    def _issue_pair(user: User) -> TokenPair:
        role = UserRole(user.role)
        return TokenPair(
            access_token=create_token(user.id, role, "access"),
            refresh_token=create_token(user.id, role, "refresh"),
        )

