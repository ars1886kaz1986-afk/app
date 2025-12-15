# jwt_types.py
from typing import TypedDict


class JWTPayload(TypedDict):
    sub: int
    email: str
    exp: int
    iat: str
    type: str
