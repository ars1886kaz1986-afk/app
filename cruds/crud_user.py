from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import User
from utils.access_token_utils import AccessTokenAuth

access_token = AccessTokenAuth()


def db_get_user_by_email(email: str, db: Session) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def db_signup(user_data, db: Session) -> User:
    existing_user = (
        db.query(User).filter(User.email == user_data.email).first()
    )
    if existing_user:
        return None
    hashed_password = access_token.generate_hashed_password(user_data.password)
    db_user = User(email=user_data.email, password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def db_login(user_data, db: Session) -> tuple[str, int]:
    email = user_data.email
    password = user_data.password
    user = db.query(User).filter(User.email == email).first()
    if not user or not access_token.verify_pw(password, user.password):
        raise HTTPException(
            status_code=401, detail="Invalid email or password"
        )
    token = access_token.encode_jwt(user.id, user.email)
    return token, user.id
