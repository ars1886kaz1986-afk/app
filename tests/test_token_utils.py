from unittest.mock import ANY, MagicMock, patch

from fastapi import HTTPException

from utils.token_utils import verify_and_refresh_tokens


def test_verify_and_refresh_tokens_with_mock(
    db: MagicMock, test_user, csrf_protect_for_test
):
    # モックの Request, Response
    mock_request = MagicMock()
    mock_response = MagicMock()

    # Cookie をモック設定
    mock_request.cookies.get.side_effect = lambda key: {
        "access_token": "expired_token",
        "refresh_token": "Bearer valid_refresh_token",
    }.get(key, None)

    # JWT 認証モックと DB モック
    with patch(
        "utils.access_token_utils.AccessTokenAuth.verify_jwt"
    ) as mock_verify_jwt, patch(
        "cruds.crud_refresh_token.db_validate_refresh_token"
    ) as mock_db_validate, patch(
        "utils.refresh_token_utils.RefreshTokenAuth.decode_refresh_token"
    ) as mock_decode_refresh, patch(
        "cruds.crud_refresh_token.db_delete_refresh_token"
    ) as mock_db_delete, patch(
        "cruds.crud_refresh_token.db_insert_refresh_token"
    ) as mock_db_insert, patch(
        "utils.access_token_utils.AccessTokenAuth.encode_jwt"
    ) as mock_encode_jwt, patch(
        "cruds.crud_user.db_get_user_by_email"
    ) as mock_get_user:

        # access_token は期限切れにする
        mock_verify_jwt.side_effect = HTTPException(
            status_code=401, detail="The JWT has expired"
        )

        # refresh_token は有効とする
        mock_decode_refresh.return_value = {
            "user_id": test_user.id,
            "email": test_user.email,
            "type": "refresh",
        }

        mock_db_validate.return_value = True
        mock_get_user.return_value = test_user

        # 呼び出し
        email = verify_and_refresh_tokens(
            mock_request, mock_response, db, csrf_protect_for_test
        )

        # 結果の検証
        assert email == test_user.email
        mock_db_validate.assert_called_once_with("valid_refresh_token", db)
        mock_db_delete.assert_called_once_with("valid_refresh_token", db)
        mock_db_insert.assert_called_once()
        mock_encode_jwt.assert_called_once()
        mock_get_user.assert_called_once_with(test_user.email, db)

        # Cookie にセットされたか確認
        mock_response.set_cookie.assert_any_call(
            key="access_token",
            value=ANY,
            httponly=True,
            samesite="none",
            secure=True,
        )
        mock_response.set_cookie.assert_any_call(
            key="refresh_token",
            value=ANY,
            httponly=True,
            samesite="none",
            secure=True,
        )
