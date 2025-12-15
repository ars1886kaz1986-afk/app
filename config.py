# ------------------------------
# アプリケーション全体で使う設定値をまとめるファイル
# 環境変数（.env）から読み込む値を管理
# ------------------------------
import os

from pydantic import ConfigDict
from pydantic_settings import BaseSettings

# ENV に応じて読み込む env ファイルを切り替え
env_mode = os.getenv("ENV", "development")  # デフォルトは development

if env_mode == "development":
    env_file = ".env.development"
elif env_mode == "production":
    env_file = ".env.production"
elif env_mode == "test":
    env_file = ".env.test"
else:
    env_file = ".env.development"  # 万一の fallback


class Settings(BaseSettings):
    # データベース接続情報
    MYSQL_USER: str
    MYSQL_PASSWORD: str
    MYSQL_HOST: str
    MYSQL_PORT: int
    MYSQL_DB: str

    # アプリケーション設定
    CSRF_KEY: str
    COOKIE_SECURE: bool = (
        True  # 本番環境は True、テスト環境では False に変更可能
    )
    CSRF_REFRESH_TOKEN_MAX_AGE: int = 24 * 60 * 60  # 1日

    # Pydantic v2 用の設定
    model_config = ConfigDict(env_file=env_file, env_file_encoding="utf-8")


# Settingsクラスのインスタンスを作成
# これをインポートして各所で設定値を使う
settings = Settings()
