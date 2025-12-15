import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException


def test_encode_refresh_token(test_user, ref_token_auth):
    # トークン発行
    token = ref_token_auth.encode_refresh_token(test_user.id, test_user.email)

    # デコードして確認
    payload = jwt.decode(
        token, ref_token_auth.secret_key, algorithms=["HS256"]
    )

    assert payload["user_id"] == test_user.id
    assert payload["email"] == test_user.email
    assert payload["type"] == "refresh"
    assert "exp" in payload
    assert payload["exp"] > time.time()
    assert "iat" in payload


def test_decode_refresh_token(test_user, ref_token_auth):
    # トークン発行
    token = ref_token_auth.encode_refresh_token(test_user.id, test_user.email)

    # デコードして確認
    payload = jwt.decode(
        token, ref_token_auth.secret_key, algorithms=["HS256"]
    )

    assert payload["user_id"] == test_user.id
    assert payload["email"] == test_user.email
    assert payload["type"] == "refresh"
    assert "exp" in payload
    assert payload["exp"] > time.time()
    assert "iat" in payload


# トークンが無い場合
def test_decode_refresh_token_no_token(ref_token_auth):
    with pytest.raises(HTTPException) as e:
        ref_token_auth.decode_refresh_token(None)
    assert e.value.status_code == 401
    assert "No refresh token" in e.value.detail


# トークンに Bearer が付いていない
def test_decode_refresh_token_invalid_format(ref_token_auth):
    invalid_token = "invalid.token.value"
    with pytest.raises(HTTPException) as e:
        ref_token_auth.decode_refresh_token(invalid_token)
    assert e.value.status_code == 401
    assert "Invalid token format" in e.value.detail


# トークンが期限切れ
def test_decode_refresh_token_expired(test_user, ref_token_auth):
    now = datetime.now(timezone.utc)
    expired_payload = {
        "exp": now - timedelta(seconds=1),  # 期限切れ
        "iat": now,
        "user_id": test_user.id,
        "email": test_user.email,
        "type": "refresh",
    }
    expired_token = jwt.encode(
        expired_payload, ref_token_auth.secret_key, algorithm="HS256"
    )
    bearer_token = f"Bearer {expired_token}"

    with pytest.raises(HTTPException) as e:
        ref_token_auth.decode_refresh_token(bearer_token)
    assert e.value.status_code == 401
    assert e.value.detail == "Refresh token has expired"


# トークンの 署名が違う / 壊れたトークン / 改ざん など
def test_decode_refresh_token_invalid_token(ref_token_auth):
    invalid_token = "Bearer this.is.invalid"
    with pytest.raises(HTTPException) as e:
        ref_token_auth.decode_refresh_token(invalid_token)
    assert e.value.status_code == 401
    assert e.value.detail == "Refresh token is not valid"


# refresh token か確認
def test_decode_refresh_token_wrong_type(test_user, ref_token_auth):
    # type が refresh 以外
    now = datetime.now(timezone.utc)
    payload = {
        "exp": now + timedelta(days=7),
        "iat": now,
        "user_id": test_user.id,
        "email": test_user.email,
        "type": "access",  # 間違ったタイプ
    }
    token = jwt.encode(payload, ref_token_auth.secret_key, algorithm="HS256")
    bearer_token = f"Bearer {token}"

    with pytest.raises(HTTPException) as e:
        ref_token_auth.decode_refresh_token(bearer_token)
    assert e.value.status_code == 401
    assert e.value.detail == "Invalid token type"
