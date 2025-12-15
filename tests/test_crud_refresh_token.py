# from datetime import datetime, timedelta, timezone

# import pytest
# from fastapi import HTTPException

# from cruds import crud_refresh_token
# from models import RefreshToken


# def test_db_insert_refresh_token(db, test_user):
#     token = "test_token123"
#     expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

#     # 保存
#     returned_token = crud_refresh_token.db_insert_refresh_token(
#         token, test_user.id, expires_at, db
#     )
#     assert returned_token == token

#     # 検証（正常系）
#     saved = db.query(RefreshToken).filter_by(token=token).first()
#     assert saved is not None
#     assert saved.user_id == test_user.id
#     # UTC aware に変換
#     saved_aware = saved.expires_at.replace(tzinfo=timezone.utc)
#     delta = abs((saved_aware - expires_at).total_seconds())
#     assert delta < 1  # 1秒以内ならOK


# def test_db_delete_refresh_token(db, test_user):
#     token = "tobedeleted"
#     expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

#     crud_refresh_token.db_insert_refresh_token(
#         token, test_user.id, expires_at, db
#     )

#     # 削除
#     crud_refresh_token.db_delete_refresh_token(token, db)

#     # 削除後の検証
#     record = db.query(RefreshToken).filter_by(token=token).first()
#     assert record is None


# def test_db_validate_refresh_token_expired(db, test_user):
#     token = "expiredtoken"
#     expires_at = datetime.now(timezone.utc) - timedelta(
#         minutes=1
#     )  # 過去に設定

#     crud_refresh_token.db_insert_refresh_token(
#         token, test_user.id, expires_at, db
#     )
#     # 期限切れ検証
#     with pytest.raises(HTTPException) as e:
#         crud_refresh_token.db_validate_refresh_token(token, db)
#     assert e.value.status_code == 401
#     assert "expired" in e.value.detail.lower()


# def test_db_validate_refresh_token_invalid(db):
#     invalid_token = "nonexistenttoken"
#     with pytest.raises(HTTPException) as e:
#         crud_refresh_token.db_validate_refresh_token(invalid_token, db)
#     assert e.value.status_code == 401
#     assert "invalid" in e.value.detail.lower()
