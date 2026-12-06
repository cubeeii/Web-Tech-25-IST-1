"""Bearer-token, role and object-ownership dependencies."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import decode_token
from app.db import get_db
from app.models import Loan, User
from app.repositories.loans import LoanRepository
from app.repositories.users import UserRepository
from app.schemas.auth import UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/token")
DatabaseSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], session: DatabaseSession
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        claims = decode_token(token, "access")
        user_id = int(claims["sub"])
    except (JWTError, KeyError, TypeError, ValueError):
        raise unauthorized from None
    user = UserRepository(session).get_by_id(user_id)
    if user is None or not user.is_active:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*allowed_roles: UserRole) -> Callable[[CurrentUser], User]:
    def role_dependency(user: CurrentUser) -> User:
        if UserRole(user.role) not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return user

    return role_dependency


def require_loan_owner(
    loan_id: int,
    user: CurrentUser,
    session: DatabaseSession,
) -> Loan:
    loan = LoanRepository(session).get(loan_id)
    if loan is None or (loan.user_id != user.id and user.role != UserRole.LIBRARIAN.value):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan not found")
    return loan


LoanAccess = Annotated[Loan, Depends(require_loan_owner)]
Member = Annotated[User, Depends(require_role(UserRole.MEMBER))]
