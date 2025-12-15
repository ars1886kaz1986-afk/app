from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from cruds import crud_refresh_token, crud_user
from utils import access_token_utils, refresh_token_utils
from utils.jwt_types import JWTPayload

acs_token_auth = access_token_utils.AccessTokenAuth()
ref_token_auth = refresh_token_utils.RefreshTokenAuth()


def verify_and_refresh_tokens(request, response, db, csrf_protect) -> str:
    """
    access_token と refresh_token を検証。
    access_token が有効 → そのまま返す。
    access_token が無効 → refresh_token を検証して新しい access_token を発行。
    成功時：Cookie に新しい access_token をセット。
    戻り値：ユーザーの email
    """
    # CSRF検証 テストではcsrf_protectをNoneにするためif文にしている
    if csrf_protect:
        csrf_token = csrf_protect.get_csrf_from_headers(request.headers)
        csrf_protect.validate_csrf(csrf_token)

    # 1. access_token を取得
    access_token = request.cookies.get("access_token")
    if access_token:
        try:
            payload: JWTPayload = acs_token_auth.verify_jwt(access_token)
            return payload["email"]
        except HTTPException as e:
            # access_tokenが期限切れの場合のみrefreshへ進む
            if e.detail == "The JWT has expired":
                pass
            # 他の理由（改ざん・不正）はそのままエラーを返す
            else:
                raise e

    # 2. access_tokenが無ければ refresh_token を取得
    refresh_cookie = request.cookies.get("refresh_token")
    if not refresh_cookie:
        raise HTTPException(status_code=401, detail="No valid refresh token")
    if not refresh_cookie.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")
    refresh_token_value = refresh_cookie.split(" ")[1]

    # 3. refresh_tokenがあれば DB で refresh_token が有効か確認
    crud_refresh_token.db_validate_refresh_token(refresh_token_value, db)

    # 4. refresh_token の JWT を検証
    payload = ref_token_auth.decode_refresh_token(refresh_token_value)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")
    email = payload["email"]

    # 5. 古いrefresh_tokenを削除
    crud_refresh_token.db_delete_refresh_token(refresh_token_value, db)

    # 6. 新しいrefresh_tokenを作成
    user = crud_user.db_get_user_by_email(email, db)
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    new_refresh_token = ref_token_auth.encode_refresh_token(
        user.id, user.email
    )
    crud_refresh_token.db_insert_refresh_token(
        new_refresh_token, user.id, expires_at, db
    )

    # 7. 新しい access_token を発行
    new_access_token = acs_token_auth.encode_jwt(user.id, email)

    # 8. Cookie にセット（自動更新）
    response.set_cookie(
        key="access_token",
        value=f"Bearer {new_access_token}",
        httponly=True,
        samesite="none",
        secure=True,
    )

    response.set_cookie(
        key="refresh_token",
        value=f"Bearer {new_refresh_token}",
        httponly=True,
        samesite="none",
        secure=True,
    )

    return email
