from datetime import datetime, timedelta, timezone

import jwt
from decouple import config
from fastapi import HTTPException

from utils.jwt_types import JWTPayload

JWT_KEY = config("JWT_KEY")


class RefreshTokenAuth:
    secret_key = JWT_KEY

    def encode_refresh_token(self, user_id: int, email: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "exp": now + timedelta(days=7),
            "iat": now,  # issued at
            "user_id": user_id,
            "email": email,
            "type": "refresh",
        }
        try:
            return jwt.encode(payload, self.secret_key, algorithm="HS256")
        except Exception:
            raise HTTPException(
                status_code=500, detail="Failed to generate the Refresh token."
            )

    def decode_refresh_token(self, token: str) -> JWTPayload:
        if not token:
            raise HTTPException(
                status_code=401,
                detail="No refresh token",
            )

        if not token.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid token format")

        refresh_value = token.split(" ")[1]

        try:
            payload = jwt.decode(
                refresh_value, self.secret_key, algorithms=["HS256"]
            )
        # トークンが期限切れの場合
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=401, detail="Refresh token has expired"
            )
        # 署名が違う / 壊れたトークン / 改ざん など
        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=401, detail="Refresh token is not valid"
            )

        # refresh token か確認
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        return payload
