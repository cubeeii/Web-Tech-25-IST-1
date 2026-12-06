"""Registration, OAuth2 password flow, refresh and current-account endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.auth import CurrentUser
from app.repositories.dependencies import get_auth_service
from app.schemas.auth import RefreshRequest, TokenPair, UserRead, UserRegister
from app.schemas.common import ErrorResponse
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["authentication"])
AuthSvc = Annotated[AuthService, Depends(get_auth_service)]
PasswordForm = Annotated[OAuth2PasswordRequestForm, Depends()]


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a member account",
    responses={
        409: {"model": ErrorResponse, "description": "Email already in use"},
        422: {"model": ErrorResponse, "description": "Invalid payload"},
    },
)
def register(payload: UserRegister, service: AuthSvc) -> UserRead:
    user = service.register(payload)
    return UserRead.model_validate(user)


@router.post(
    "/token",
    response_model=TokenPair,
    status_code=status.HTTP_200_OK,
    summary="Issue access and refresh tokens",
    responses={401: {"model": ErrorResponse, "description": "Incorrect email or password"}},
)
def token(form: PasswordForm, service: AuthSvc) -> TokenPair:
    return service.authenticate(form.username, form.password)


@router.post(
    "/refresh",
    response_model=TokenPair,
    status_code=status.HTTP_200_OK,
    summary="Exchange a refresh token for a new token pair",
    responses={
        401: {"model": ErrorResponse, "description": "Invalid or expired refresh token"}
    },
)
def refresh(payload: RefreshRequest, service: AuthSvc) -> TokenPair:
    return service.refresh(payload.refresh_token)


@router.get(
    "/me",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
    summary="Get the authenticated account",
    responses={
        401: {"model": ErrorResponse, "description": "Missing, invalid or expired access token"}
    },
)
def me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)
