# from models import RefreshToken
from unittest.mock import ANY, AsyncMock, patch

from models import RefreshToken


def test_get_csrf_token(client):
    response = client.get("/api/csrf-token")

    assert response.status_code == 200

    data = response.json()
    assert "csrf_token" in data
    assert isinstance(data["csrf_token"], str)
    assert len(data["csrf_token"]) > 0

    # cookie の確認
    csrf_cookie = response.cookies.get("csrf_refresh_token")
    assert csrf_cookie is not None
    assert len(csrf_cookie) > 0

    # Cache-Control の確認
    assert response.headers.get("Cache-Control") == "no-store"


def test_refresh_csrf_token(client, csrf_protect_for_test):
    # モックする CSRF トークンの値
    mock_csrf_token = "mock_access_token"
    mock_csrf_refresh_token = "mock_refresh_token"

    # validate_csrf は async なので AsyncMock を使う
    with patch(
        "fastapi_csrf_protect.core.CsrfProtect.validate_csrf",
        new_callable=AsyncMock,
    ) as mock_validate, patch(
        "fastapi_csrf_protect.core.CsrfProtect.generate_csrf_tokens",
        return_value=(mock_csrf_token, mock_csrf_refresh_token),
    ):
        # refresh_token をクッキーにセット
        client.cookies.set("csrf_refresh_token", "dummy_refresh_token")

        response = client.post("/api/refresh-csrf-token")

        # ステータスコード確認
        assert response.status_code == 200

        # レスポンス body に csrf_token があるか
        data = response.json()
        assert data["csrf_token"] == mock_csrf_token

        # Cookie が正しくセットされているか
        cookie_value = response.cookies.get("csrf_refresh_token")
        assert cookie_value == mock_csrf_refresh_token

        # validate_csrf が呼ばれたことを確認
        mock_validate.assert_awaited_once_with("dummy_refresh_token")


def test_signup_success(client, csrf_token):
    # 新しいユーザー情報
    user_data = {"email": "newuser@test.com", "password": "password123"}
    # POST リクエスト
    response = client.post(
        "/api/register", json=user_data, headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == user_data["email"]


def test_signup_duplicate_email(client, test_user, csrf_token):
    # すでに存在する test_user のメールで登録
    user_data = {"email": test_user.email, "password": "password123"}

    response = client.post(
        "/api/register", json=user_data, headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 400
    data = response.json()
    assert data["detail"] == "Email already registered"


def test_login_success(client, db, test_user, csrf_token):
    user_data = {"email": "test@test.com", "password": "password123"}
    response = client.post(
        "/api/login", json=user_data, headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["message"] == "Token generated successfully"
    assert "access_token" in data
    assert data["token_type"] == "Bearer"
    # Cookie チェック
    cookies = response.cookies
    assert "access_token" in cookies
    assert "refresh_token" in cookies
    # refresh_token が DB に保存されているか確認
    user_id = test_user.id
    saved_token = (
        db.query(RefreshToken).filter(RefreshToken.user_id == user_id).first()
    )

    assert saved_token is not None
    assert saved_token.token != ""


def test_login_invalid_password(client, csrf_token):
    user_data = {"email": "test@test.com", "password": "wrongpassword"}
    response = client.post(
        "/api/login", json=user_data, headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Invalid email or password"


def test_login_nonexistent_user(client, csrf_token):
    user_data = {"email": "nouser@test.com", "password": "password123"}
    response = client.post(
        "/api/login", json=user_data, headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Invalid email or password"


def test_logout(client, db, test_user, csrf_token):
    # まずログインして refresh_token を取得
    user_data = {"email": test_user.email, "password": "password123"}
    login_response = client.post(
        "/api/login", json=user_data, headers={"X-CSRF-Token": csrf_token}
    )
    assert login_response.status_code == 200
    refresh_cookie = login_response.cookies.get("refresh_token")
    assert refresh_cookie is not None
    token_value = refresh_cookie.split(" ")[
        1
    ]  # "Bearer <token>" からトークン部分だけ取得

    cookies = {
        "refresh_token": login_response.cookies.get("refresh_token"),
        "access_token": login_response.cookies.get("access_token"),
    }

    # logout 実行
    response = client.post(
        "/api/logout", headers={"X-CSRF-Token": csrf_token}, cookies=cookies
    )
    data = response.json()
    assert data["message"] == "Successfully logged-out"

    # Cookie は削除済みか確認
    cookies = response.cookies
    assert cookies.get("access_token") is None
    assert cookies.get("refresh_token") is None

    # DB 上のリフレッシュトークンも削除されているか確認
    token_in_db = (
        db.query(RefreshToken)
        .filter(RefreshToken.token == token_value)
        .first()
    )
    assert token_in_db is None


def test_refresh_token_endpoint(client):
    dummy_refresh_token = "dummy_refresh_token"
    dummy_access_token = "dummy_access_token"
    dummy_new_refresh_token = "dummy_new_refresh_token"
    dummy_payload = {"user_id": 1, "email": "test@test.com", "exp": 9999999999}

    # DB 関数とトークン関数をモック
    with patch(
        "routers.route_auth.crud_refresh_token.db_validate_refresh_token"
    ) as mock_validate, patch(
        "routers.route_auth.crud_refresh_token.db_delete_refresh_token"
    ) as mock_delete, patch(
        "routers.route_auth.crud_refresh_token.db_insert_refresh_token"
    ) as mock_insert, patch(
        "utils.refresh_token_utils.RefreshTokenAuth.decode_refresh_token",
        return_value=dummy_payload,
    ) as mock_decode, patch(
        "utils.refresh_token_utils.RefreshTokenAuth.encode_refresh_token",
        return_value=dummy_new_refresh_token,
    ) as mock_encode_refresh, patch(
        "utils.access_token_utils.AccessTokenAuth.encode_jwt",
        return_value=dummy_access_token,
    ) as mock_encode_jwt:

        # クライアント Cookie に古い refresh_token をセット
        client.cookies.set("refresh_token", f"Bearer {dummy_refresh_token}")

        response = client.post("/api/refresh")

        # ステータスコード確認
        assert response.status_code == 200

        # Cookie に新しい access_token と refresh_token がセットされているか確認
        access_cookie = response.cookies.get("access_token").strip('"')
        refresh_cookie = response.cookies.get("refresh_token").strip('"')
        assert access_cookie == f"Bearer {dummy_access_token}"
        assert refresh_cookie == f"Bearer {dummy_new_refresh_token}"

        # 各モックが正しく呼ばれたことを確認
        mock_validate.assert_called_once_with(dummy_refresh_token, ANY)
        mock_decode.assert_called_once_with(dummy_refresh_token)
        mock_encode_jwt.assert_called_once_with(
            dummy_payload["user_id"], dummy_payload["email"]
        )
        mock_encode_refresh.assert_called_once_with(
            dummy_payload["user_id"], dummy_payload["email"]
        )
        mock_delete.assert_called_once_with(dummy_refresh_token, ANY)
        mock_insert.assert_called_once_with(
            dummy_new_refresh_token,
            dummy_payload["user_id"],
            dummy_payload["exp"],
            ANY,
        )
