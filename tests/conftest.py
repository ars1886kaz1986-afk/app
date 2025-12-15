# flake8: noqa
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from fastapi_csrf_protect import CsrfProtect
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import settings
from cruds import crud_user
from db.session import get_db
from main import app
from models import User
from schemas import UserCreate
from utils.refresh_token_utils import RefreshTokenAuth

# MySQLテストDB用URL
SQLALCHEMY_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

# 環境変数が設定されていなければ分かりやすくする為にエラーを出す
if not SQLALCHEMY_DATABASE_URL:
    raise ValueError("TEST_DATABASE_URL is not set")

engine = create_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=engine
)


@pytest.fixture
def test_settings():
    # テスト用に値を上書きしたい場合はここで変更可能
    # settings.COOKIE_SECURE = False など
    return settings


@pytest.fixture
def db():
    db_session = TestingSessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c


@pytest.fixture
def csrf_token():
    return "test_csrf_token"


@pytest.fixture
def csrf_refresh_token():
    return "test_csrf_refresh_token"


@pytest.fixture
def csrf_protect_for_test():
    """
    テスト環境用の CSRF 保護。
    ENV=test なら None を返す（CSRF チェックスキップ）。
    """
    if os.getenv("ENV") == "test":
        return None
    # 本番・開発環境向けに本物を返す場合
    return CsrfProtect()


@pytest.fixture
def ref_token_auth():
    return RefreshTokenAuth()


@pytest.fixture
def test_user(db: Session):
    print(">>>test_user fixture start")
    # 既存ユーザーがいたら削除
    db.query(User).filter(User.email == "test@test.com").delete()
    db.commit()
    # 先にテストユーザーを作る
    user = crud_user.db_signup(
        UserCreate(email="test@test.com", password="password123"), db
    )
    db.commit()  # ここでIDが確定
    db.refresh(user)  # DBから最新状態を取得してidを反映
    print(">>>Created user:", user)
    return user


# utils.token_utils.verify_and_refresh_token をモックして、認証済みのクライアントを返す fixture
# return_value は patch や Mock で関数が呼ばれた時に返す値を指定するオプション
@pytest.fixture
def client_with_auth(client, test_user):
    with patch(
        "utils.token_utils.verify_and_refresh_tokens",
        return_value=test_user.email,
    ):
        yield client
