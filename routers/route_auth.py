# Todo 本番では samesite="none" にする
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi_csrf_protect import CsrfProtect
from sqlalchemy.orm import Session

from config import settings
from cruds import crud_refresh_token, crud_user
from db.session import get_db
from schemas import (
    Csrf,
    SuccessMsg,
    TokenResponse,
    UserCreate,
    UserInfo,
    UserLogin,
)
from utils import access_token_utils, csrf_utils, refresh_token_utils

router = APIRouter(prefix="/api", tags=["Auth"])
acs_token_auth = access_token_utils.AccessTokenAuth()
ref_token_auth = refresh_token_utils.RefreshTokenAuth()


@router.get("/csrf-token", response_model=Csrf)
def get_csrf_token(
    request: Request, response: Response, csrf_protect: CsrfProtect = Depends()
):
    csrf_token, csrf_refresh_token = csrf_protect.generate_csrf_tokens()
    response.set_cookie(
        key="csrf_refresh_token",
        value=f"{csrf_refresh_token}",
        httponly=True,
        samesite="none",
        secure=False,  # Todo 本番では True
        max_age=settings.CSRF_REFRESH_TOKEN_MAX_AGE,
    )
    response.headers["Cache-Control"] = "no-store"  # キャッシュ防止
    return Csrf(csrf_token=csrf_token)


# refresh_csrf_token を検証して新しい access_csrf_token を発行
@router.post("/refresh-csrf-token", response_model=Csrf)
async def refresh_csrf_token(
    request: Request, response: Response, csrf_protect: CsrfProtect = Depends()
):
    csrf_refresh_token = request.cookies.get("csrf_refresh_token")
    if not csrf_refresh_token:
        raise HTTPException(
            status_code=403, detail="Csrf refresh token missing"
        )
    # ここでクライアントから送られた refresh token を検証
    try:
        await csrf_protect.validate_csrf(csrf_refresh_token)
    except Exception:
        raise HTTPException(
            status_code=403, detail="Invalid Csrf refresh token"
        )

    csrf_token, csrf_refresh_token = csrf_protect.generate_csrf_tokens()
    # refresh token の値を取得してセット
    if csrf_refresh_token:
        response.set_cookie(
            key="csrf_refresh_token",
            value=csrf_refresh_token,
            httponly=True,
            samesite="none",
            secure=False,  # Todo 本番では True
            max_age=settings.CSRF_REFRESH_TOKEN_MAX_AGE,
        )
    response.headers["Cache-Control"] = "no-store"  # キャッシュ防止
    return Csrf(csrf_token=csrf_token)


@router.post(
    "/register",
    response_model=UserInfo,
)
def signup(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    _csrf=Depends(csrf_utils.verify_csrf),
):
    new_user = crud_user.db_signup(user_data, db)
    if not new_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return new_user


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: Request,
    response: Response,
    user_data: UserLogin,
    db: Session = Depends(get_db),
    _csrf=Depends(csrf_utils.verify_csrf),
):
    token, user_id = crud_user.db_login(user_data, db)
    new_refresh_token = ref_token_auth.encode_refresh_token(
        user_id, user_data.email
    )
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    crud_refresh_token.db_insert_refresh_token(
        new_refresh_token, user_id, expires_at, db
    )
    response.set_cookie(
        key="access_token",
        value=f"Bearer {token}",
        httponly=True,
        samesite="none",
        secure=False,  # True で HTTPS の時だけ Cookie を送る # Todo 本番では True
    )
    response.set_cookie(
        key="refresh_token",
        value=f"Bearer {new_refresh_token}",
        httponly=True,
        samesite="none",
        secure=False,  # Todo 本番では True
        max_age=7 * 24 * 60 * 60,
    )
    return TokenResponse(access_token=token)


@router.post("/logout", response_model=SuccessMsg)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _csrf=Depends(csrf_utils.verify_csrf),
):
    refresh_cookie = request.cookies.get("refresh_token")
    if not refresh_cookie:
        raise HTTPException(status_code=401, detail="Refresh token missing")
    if not refresh_cookie.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")
    refresh_token_value = refresh_cookie.split(" ")[1]
    crud_refresh_token.db_delete_refresh_token(refresh_token_value, db)
    response.set_cookie(
        key="access_token",
        value="",
        httponly=True,
        samesite="none",
        secure=False,  # Todo 本番では True
        max_age=0,
    )
    response.set_cookie(
        key="refresh_token",
        value="",
        httponly=True,
        samesite="none",
        secure=False,  # Todo 本番では True
        max_age=0,
    )
    return {"message": "Successfully logged-out"}


# フロントがアプリ起動時にログイン状態を確認する
@router.get("/user", response_model=UserInfo)
def get_current_user(request: Request, response: Response):
    token = request.cookies.get("access_token")
    payload = acs_token_auth.verify_jwt(token)
    current_user_email = payload["email"]
    return UserInfo(email=current_user_email)


@router.post("/refresh")
def refresh_token(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _csrf=Depends(csrf_utils.verify_csrf),
):
    # refresh_token を取得
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=403, detail="Csrf refresh token missing"
        )
    if not refresh_token.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")

    refresh_token = refresh_token.split(" ")[1]

    # refresh_token を検証
    crud_refresh_token.db_validate_refresh_token(refresh_token, db)

    # refresh_token をデコード
    payload = ref_token_auth.decode_refresh_token(refresh_token)

    user_id = payload["user_id"]
    email = payload["email"]
    # access_token を発行
    access_token = acs_token_auth.encode_jwt(user_id, email)

    # 新しい refresh_token を発行
    new_refresh_token = ref_token_auth.encode_refresh_token(user_id, email)

    # 古い refresh_token を消して新しい refresh_token を DB に登録
    crud_refresh_token.db_delete_refresh_token(refresh_token, db)
    expires_at = payload["exp"]
    crud_refresh_token.db_insert_refresh_token(
        new_refresh_token, user_id, expires_at, db
    )

    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        samesite="none",
        secure=False,  # Todo 本番では True
    )
    response.set_cookie(
        key="refresh_token",
        value=f"Bearer {new_refresh_token}",
        httponly=True,
        samesite="none",
        secure=False,  # Todo 本番では True
        max_age=7 * 24 * 60 * 60,
    )
