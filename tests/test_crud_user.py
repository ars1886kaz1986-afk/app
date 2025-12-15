# import pytest
# from fastapi import HTTPException
# from sqlalchemy.orm import Session

# from cruds.crud_user import db_get_user_by_email, db_login, db_signup
# from models import User
# from schemas import UserCreate, UserLogin
# from utils import access_token_utils

# auth = access_token_utils.AccessTokenAuth()


# def test_get_user_by_email(db: Session, test_user):
#     email = test_user.email
#     user = db_get_user_by_email(email, db)
#     assert user.email == test_user.email
#     assert auth.verify_pw("password123", test_user.password)


# def test_get_user_by_email_nonexistent(db: Session):
#     with pytest.raises(HTTPException) as exc_info:
#         db_get_user_by_email("noexist@test.com", db)
#     assert exc_info.value.status_code == 404
#     assert exc_info.value.detail == "User not found"


# def test_db_signup(db: Session):
#     db.query(User).filter(User.email == "test@test.com").delete()
#     db.commit()
#     user = db_signup(
#         UserCreate(email="test@test.com", password="password123"), db
#     )
#     assert user.email == "test@test.com"
#     assert auth.verify_pw("password123", user.password)


# def test_db_login(db: Session, test_user):
#     user_data = UserLogin(email=test_user.email, password="password123")
#     token, user_id = db_login(user_data, db)
#     assert isinstance(token, str)
#     assert token != ""

#     assert user_id == test_user.id
