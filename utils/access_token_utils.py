from datetime import datetime, timedelta, timezone

import jwt
from decouple import config
from fastapi import HTTPException
from passlib.context import CryptContext

from utils.jwt_types import JWTPayload

JWT_KEY = config("JWT_KEY")


class AccessTokenAuth:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    secret_key = JWT_KEY

    def generate_hashed_password(self, password: str) -> str:
        return self.pwd_context.hash(password)

    def verify_pw(self, plain_pw: str, hashed_pw: str) -> bool:
        return self.pwd_context.verify(plain_pw, hashed_pw)

    def encode_jwt(self, user_id: int, email: str) -> str:
        # 有効期限5分
        # 発行時間
        # サブジェクト（ユーザー識別）
        # パスワードやクレジットカードの情報は入れないこと
        now = datetime.now(timezone.utc)
        payload = {
            "exp": now + timedelta(minutes=5),
            "iat": now,  # issued at
            "user_id": user_id,
            "email": email,
            "type": "access",
        }
        try:
            token = jwt.encode(payload, self.secret_key, algorithm="HS256")
            return token
        except Exception:
            raise HTTPException(
                status_code=500, detail="Failed to generate the JWT token."
            )

    def decode_jwt(self, token: str) -> JWTPayload:
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="The JWT has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="JWT is not valid")

    def verify_jwt(self, token: str) -> JWTPayload:
        if not token:
            raise HTTPException(
                status_code=401,
                detail="No access token",
            )
        # startswith() は文字列の先頭が指定文字列で始まっているかをチェックするメソッド
        # API の世界では 認可方式（Bearer 認証）を示すラベルが必須なので、Bearer がない時点で不正リクエスト扱い
        if not token.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid token format")

        # JWT 本体だけを取り出す
        jwt_value = token.split(" ")[1]
        payload = self.decode_jwt(jwt_value)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        return payload
